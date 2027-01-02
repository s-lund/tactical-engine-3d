"""Deterministic interpreter for validated district candidates.

This backend integration API is deliberately separate from legacy WorldSession
and the public scenario registry. No fixture IDs, prose parsing or model calls.
Transactions publish state, arena and RNG together; disk durability is BM06.
"""
from __future__ import annotations

from collections import OrderedDict
from fast_copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
import random
from threading import RLock
from typing import Callable
from uuid import uuid4

import gear
from adventure import candidate as c
from adventure import candidate_v2 as c2
from adventure import candidate_v3 as c3
from adventure import candidate_v6 as c6
from adventure import candidate_v8 as c8
from adventure import district_state as d
from adventure import district_services as services
from adventure import district_devices as devices
from adventure.candidate_validation import walk
from adventure.composition_current import Package, compose, initial_entries
from adventure.loader import load_candidate, load_catalog_fast as load_catalog
from adventure.resources import stand_outside_combat
from adventure.text_assets import TextCatalog
from game import GameSession
from models import CharacterRecord, GameAction, LevelUpAction, SpellChoicesAction
from game_c5_revivify_inventory_delta import RevivalDiamondDebit, RevivalReplayBaseline
from srd.character import unit_from_character


class IntentError(ValueError):
    """Stable internal rejection code; clients supply reviewed interface copy."""


WEB_DEPARTURE_BLOCKED_REASON = (
    "A party member is still caught in a spider web. Open the Room map and choose "
    "Attack the binding web to free them before leaving."
)


@dataclass
class Work:
    state: d.State
    rng: random.Random
    game: GameSession | None = None
    revival_game: GameSession | None = None
    revived_this_intent: set[str] = field(default_factory=set)
    revival_debit_acknowledgements: dict[str, RevivalDiamondDebit] = field(default_factory=dict)
    revival_replay_proofs: set[str] = field(default_factory=set)
    revival_replay_baselines: dict[str, RevivalReplayBaseline] = field(default_factory=dict)
    checkpoint: tuple[d.State, object] | None = None
    # Interface lines for this commit only (BM18 heal rolls); never persisted.
    notes: list[str] = field(default_factory=list)
    # One server-owned identity retained by the actual optional-check closure.
    operation_transaction_id: str | None = None
    # Result-only context from an actual completed handler, never durable state.
    operation_target: tuple[str, str] | None = None


@dataclass
class CheckReplay:
    mutate: Callable[[Work], None]
    answers: list
    signature: object
    view: object
    rest_choice: bool


def condition(value: c.Condition, state: d.State, program=None, operation_target=None) -> bool:
    from adventure.district_v8_operations import condition_v8
    successor = condition_v8(value, state, program, operation_target)
    if successor is not None:
        return successor
    if isinstance(value, c6.ConfirmedPartyLevel):
        from adventure.district_level_gate import confirmed_party_level
        return confirmed_party_level(state.party, value.level)
    if isinstance(value, c6.SpanPhase):
        return state.authored_spans[value.span].phase == value.phase
    if isinstance(value, c.Always):
        return True
    if isinstance(value, c.All):
        return all(condition(v, state, program, operation_target) for v in value.conditions)
    if isinstance(value, c.AnyOf):
        return any(condition(v, state, program, operation_target) for v in value.conditions)
    if isinstance(value, c.Flag):
        return state.flags[value.flag] == value.value
    if isinstance(value, c.QuestStatus):
        return state.quests[value.quest] in value.states
    if isinstance(value, c.Facts):
        return value.minimum <= len(state.facts.intersection(value.facts)) <= value.maximum
    if isinstance(value, c.SourceState):
        return state.sources[value.source].status == value.state
    if isinstance(value, c.EncounterStatus):
        return state.encounters[value.encounter] == value.state
    if isinstance(value, c.Light):
        return services.has_light(state, value.minimum_rounds) == value.active
    if isinstance(value, c.Attempted):
        return (value.attempt in state.attempts) == value.value
    if isinstance(value, c.CacheStatus):
        return state.caches[value.cache].revealed == value.value
    if isinstance(value, c2.CampaignFact):
        return (value.fact in state.campaign_facts) == value.value
    if isinstance(value, c2.PartyLevelBelow):
        return any(record.class_level < value.level for key, record in state.party.records.items()
                   if not state.party.units[key].dead)
    if isinstance(value, c2.TrapArmed):
        return (state.traps[value.trap].status == "armed") == value.value
    if isinstance(value, c3.TrapStatus):
        return state.traps[value.trap].status == value.state
    if isinstance(value, c2.TrapFound):
        return (value.tier in state.traps[value.trap].found) == value.value
    if isinstance(value, c2.ContainerOpen):
        return (state.containers[value.container].status == "open") == value.value
    if isinstance(value, c2.ContainerTaken):
        return state.containers[value.container].taken == value.value
    raise TypeError(f"unsupported_condition:{type(value).__name__}")


TABLES = ("locations", "actions", "quests", "routes", "actors", "facts", "flags", "item_sources",
          "items", "caches", "encounters", "rewards", "documents", "campaign_facts", "traps",
          "containers", "shops", "services", "personal_supplies", "authored_spans", "authored_objects")


_COMPOSED_SESSION_LOCK = RLock()
_COMPOSED_SESSION_SEEN: OrderedDict[tuple, None] = OrderedDict()
_COMPOSED_SESSION_SEEN_MAX = 128
_COMPOSED_SESSION_CACHE: OrderedDict[tuple, tuple] = OrderedDict()
_COMPOSED_SESSION_MAX = 8


def _compose_session_packages(ir, catalog, bindings, districts):
    """Fail-closed 2-hit guarded cache for repeated immutable `(packages, program)` inputs.

    One-off synthetic test packages bypass guard compilation completely (zero miss penalty).
    Repeatedly reused package graphs (such as the registered Blackmarsh campaign singletons)
    are verified on BOTH inputs and outputs via fail-closed `GraphStorageGuard.unchanged()`;
    any mutation anywhere in the input or output graph evicts the entry and rebuilds fresh.
    """
    if (
        catalog is None
        or bindings is None
        or any(not isinstance(p, Package) or p.catalog is None or p.bindings is None for p in districts)
    ):
        primary = Package.of(ir, catalog, bindings)
        packages = [primary, *(Package.of(p.ir, p.catalog, p.bindings) for p in districts)]
        return packages, compose(packages)
    inputs = (ir, catalog, bindings, *(item for p in districts for item in (p.ir, p.catalog, p.bindings)))
    key = tuple(id(obj) for obj in inputs)
    with _COMPOSED_SESSION_LOCK:
        cached = _COMPOSED_SESSION_CACHE.get(key)
        if cached is not None and all(a is b for a, b in zip(cached[0], inputs)):
            in_guard, out_guard = cached[1], cached[2]
            try:
                ok = in_guard.unchanged() and out_guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _COMPOSED_SESSION_CACHE.move_to_end(key)
                return list(cached[3]), cached[4]
            _COMPOSED_SESSION_CACHE.pop(key, None)
        seen_before = key in _COMPOSED_SESSION_SEEN
        if not seen_before:
            _COMPOSED_SESSION_SEEN[key] = None
            while len(_COMPOSED_SESSION_SEEN) > _COMPOSED_SESSION_SEEN_MAX:
                _COMPOSED_SESSION_SEEN.popitem(last=False)
        else:
            _COMPOSED_SESSION_SEEN.move_to_end(key)
    primary = Package.of(ir, catalog, bindings)
    packages = [primary, *(Package.of(p.ir, p.catalog, p.bindings) for p in districts)]
    program = compose(packages)
    if seen_before:
        from adventure.program_identity import compile_graph_storage_guard
        in_guard = compile_graph_storage_guard(
            inputs,
            node_limit=120_000,
            max_node_limit=120_000,
            strict_models=False,
            allow_enums_and_paths=True,
        )
        out_guard = (
            compile_graph_storage_guard(
                (tuple(packages), program),
                node_limit=120_000,
                max_node_limit=120_000,
                reuse_program_guard=True,
                strict_models=False,
                allow_enums_and_paths=True,
            )
            if in_guard is not None
            else None
        )
        if in_guard is not None and out_guard is not None:
            try:
                clean = in_guard.unchanged() and out_guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                clean = False
            if clean:
                with _COMPOSED_SESSION_LOCK:
                    _COMPOSED_SESSION_CACHE[key] = (inputs, in_guard, out_guard, tuple(packages), program)
                    _COMPOSED_SESSION_CACHE.move_to_end(key)
                    while len(_COMPOSED_SESSION_CACHE) > _COMPOSED_SESSION_MAX:
                        _COMPOSED_SESSION_CACHE.popitem(last=False)
    return packages, program


class _DistrictSessionBase:
    def __init__(self, ir, party: list[CharacterRecord] | d.Party, *,
                 catalog: TextCatalog | None = None, bindings: d.Bindings | None = None,
                 rng: random.Random | None = None, instance_id: str | None = None,
                 districts: tuple[Package, ...] | list[Package] = (),
                 _restore_state: d.State | None = None):
        # The primary package keeps the historical single-package surface
        # (ir/catalog/bindings); districts join through the composed program.
        self.packages, self.program = _compose_session_packages(ir, catalog, bindings, districts)
        primary = self.packages[0]
        self.ir, self.catalog, self.bindings = primary.ir, primary.catalog, primary.bindings
        self.texts = {row.id: row for p in self.packages for row in p.catalog.assets}
        for name in TABLES:
            setattr(self, name, {row.id: row for row in getattr(self.program, name)})
        self._validate_bindings()
        # Candidate v5 (BM20): description variants an extending package attaches
        # to an imported location; later packages take precedence over earlier ones.
        self.description_overrides: dict[str, list] = {}
        for package in reversed(self.packages):
            for row in getattr(package.ir, "imported_descriptions", []):
                self.description_overrides.setdefault(row.location, []).extend(row.variants)
        for encounter in self.program.encounters:
            callbacks = [a for a in self.program.actions if a.trigger == "combat_resolved" and a.encounter == encounter.id]
            if len(callbacks) != 1 or not isinstance(callbacks[0].resolution, c.Fixed):
                raise ValueError(f"runtime_requires_one_fixed_combat_callback:{encounter.id}")
            if callbacks[0].duration_rounds or callbacks[0].confirmation:
                raise ValueError(f"runtime_requires_immediate_combat_callback:{encounter.id}")
        for action in self.program.actions:
            outcomes = ([action.resolution.result] if isinstance(action.resolution, c.Fixed)
                        else [action.resolution.success, action.resolution.failure])
            if action.duration_rounds and any(isinstance(effect, c.StartEncounter)
                    for outcome in outcomes for effect in outcome.effects):
                raise ValueError(f"runtime_requires_immediate_encounter_start:{action.id}")
        if isinstance(party, list):
            records = {r.id: r.model_copy(deep=True) for r in party}
            if len(records) != len(party):
                raise ValueError("duplicate_party_identity")
            units = {key: unit_from_character(r, (0, 0), "N", unit_id=key)
                     for key, r in records.items()}
            portable = d.Party(records=records, units=units,
                               currency_gp=sum(r.gold_gp for r in records.values()))
        else:
            portable = party.model_copy(deep=True)
        if not 1 <= len(portable.records) <= self.program.party_size:
            raise ValueError("invalid_party_size")
        if portable.records.keys() != portable.units.keys():
            raise ValueError("party_resource_identity_mismatch")
        if portable.currency_gp != sum(r.gold_gp for r in portable.records.values()):
            raise ValueError("party_currency_mismatch")
        if _restore_state is not None:
            state = _restore_state.model_copy(deep=True, update={'party': portable})
        else:
            entries = [initial_entries(p.ir) for p in self.packages]
            merged = {key: {k: v for row in entries for k, v in row[key].items()}
                      for key in ("quests", "flags", "sources", "caches", "traps", "containers",
                                  "encounters", "actor_outcomes", "authored_spans", "authored_objects",
                                  "monster_webs", "web_aftermath_positions")}
            known = set().union(*(row["known_locations"] for row in entries))
            state = d.State(instance_id=instance_id or str(uuid4()), package_id=self.ir.id,
                location=self.ir.entry, party=portable, **merged,
                known_locations=known | {self.ir.entry}, visited_locations=set())
            from adventure.botanical_scene_positions import first_scene_receipt, first_native_scene_receipt
            # Obtain both first-entry receipts before changing the new State.
            spatial_receipt = first_scene_receipt(self.program, state)
            native_receipt = first_native_scene_receipt(self.program, state)
            if spatial_receipt is not None:
                state.scene_positions[state.location] = spatial_receipt
            if native_receipt is not None:
                state.native_scene_receipts[state.location] = native_receipt
            state.visited_locations.add(self.ir.entry)
        self._work = Work(state, deepcopy(rng) if rng is not None else random.Random())
        self._lock = RLock()
        self._pending_check: CheckReplay | None = None
        self._operation_handlers = {}
        for package in self.packages:
            if isinstance(package.ir, c6.Candidate):
                operations = [action for action in package.ir.actions
                              if isinstance(action.resolution, c6.HeroOperation)]
                if not operations:
                    continue
                # Lazy import avoids Work/condition import cycles. A new operation
                # has no fallback to a fixed author's success assertion.
                try:
                    from adventure.botanical_operations import BotanicalOperations
                except ModuleNotFoundError as error:
                    if error.name != 'adventure.botanical_operations':
                        raise
                    raise ValueError('runtime_operation_consumer_missing:botanical_operations') from error
                handlers = BotanicalOperations(package.ir, self.program).handlers()
                for action in operations:
                    if isinstance(action.resolution.operation, c6.ApproachRetainedWeb):
                        from game_botanical_web_approach import validate_approach_definition
                        if not isinstance(self, QuietMovementSessionMixin):
                            raise ValueError('runtime_actual_web_approach_consumer_required')
                        validate_approach_definition(self.program, action)
                        continue  # The exact staged quiet movement intent owns this action.
                    if isinstance(action.resolution.operation, (c6.DamageAuthoredObject, c6.FreeRetainedWeb)):
                        from adventure.district_object_round import DistrictObjectRoundMixin
                        if not isinstance(self, DistrictObjectRoundMixin):
                            raise ValueError('runtime_actual_object_round_consumer_required')
                        continue
                    handler = handlers.get(action.resolution.operation.op)
                    if handler is None:
                        raise ValueError(f'runtime_operation_consumer_missing:{action.id}')
                    self._operation_handlers[action.id] = handler

    @property
    def runtime_bindings(self) -> d.Bindings:
        """Primary bindings (still assignable for probes) plus each district's own."""
        rows = [self.bindings, *(p.bindings for p in self.packages[1:])]
        navigation = {k: v for b in rows for k, v in b.navigation.items()}
        for action in self.program.actions:
            nav = getattr(action, "navigation", None)
            if nav is not None:
                navigation[action.id] = nav.model_dump()
        return d.Bindings(navigation=navigation,
                          objectives={k: v for b in rows for k, v in b.objectives.items()},
                          quest_visibility={k: v for b in rows for k, v in b.quest_visibility.items()})

    @classmethod
    def load(cls, path: Path, party: list[CharacterRecord] | d.Party, **kwargs):
        return cls(load_candidate(path), party, **kwargs)

    @property
    def state(self) -> d.State:
        with self._lock:
            return self._work.state.model_copy(deep=True)

    def rng_state(self):
        with self._lock:
            return self._work.rng.getstate()

    def _combat_state_for_work(self, target_work: Work):
        if target_work.game is None:
            return None
        if not any(row.location == target_work.state.location
                   for row in self.program.measured_scenes):
            return deepcopy(target_work.game).to_state()
        # Read-only canonical speculation: keep the entire Work graph and
        # bind its actual Source/Native consumers before projecting it.
        # No action observation, elapsed debit, revision or publication.
        work = deepcopy(target_work)
        state, game = work.state, work.game
        from game_botanical_scene_elapsed import (
            native_elapsed_projection, bind_native_combat_resources)
        with native_elapsed_projection(self, target_work, work):
            if getattr(game, '_authored_object_owner', None) is not None:
                from dataclasses import replace
                game._authored_object_owner = replace(game._authored_object_owner,
                    program=self.program, state=state)
                from adventure.botanical_object_burning import bind_authored_object_burning
                bind_authored_object_burning(game, self.program, work)
            if game.botanical_context is not None:
                game.bind_monster_web_state(self.program, state)
            from game_botanical_scene_runtime import bind_scene_runtime
            bind_scene_runtime(game, self.program, work)
            bind_native_combat_resources(self.program, work, game)
            view = game.to_state()
            from game_botanical_scene_elapsed import actual_current_source_areas
            view.areas = [area for _, area in actual_current_source_areas(game)]
            return view

    def combat_state(self):
        with self._lock:
            return self._combat_state_for_work(self._work)

    def _text(self, ref: c.TextRef) -> d.Text:
        return d.Text(id=ref.text_id, text=self.texts[ref.text_id].text)

    def _validate_bindings(self):
        for key, nav in self.runtime_bindings.navigation.items():
            action = self.actions.get(key)
            if (action is None or action.trigger != "player" or action.duration_rounds
                    or not isinstance(action.resolution, c.Fixed) or action.resolution.result.effects):
                raise ValueError(f"navigation_requires_free_presentation_action:{key}")
            if isinstance(nav, d.OpenDocument):
                doc = self.documents.get(nav.document)
                if doc is None or (not getattr(doc, "portable", False) and doc.location != action.location):
                    raise ValueError(f"document_binding_location:{key}")
        attempts = {a.resolution.attempt for a in self.program.actions
                    if isinstance(a.resolution, c.SkillCheck)}
        objective_groups = dict(self.runtime_bindings.objectives)
        for quest, visible in self.runtime_bindings.quest_visibility.items():
            if quest not in self.quests:
                raise ValueError("quest_visibility_reference")
            objective_groups[quest] = [*objective_groups.get(quest, []),
                d.Objective(id="__visibility", text=self.quests[quest].title, done=visible)]
        for quest, rows in objective_groups.items():
            if quest not in self.quests or len({r.id for r in rows}) != len(rows):
                raise ValueError(f"invalid_objective_binding:{quest}")
            for row in rows:
                if row.text.text_id not in self.texts:
                    raise ValueError(f"missing_objective_text:{row.id}")
                for _, node in walk(row.done):
                    if isinstance(node, c.Flag) and node.flag not in self.flags:
                        raise ValueError("objective_flag")
                    if isinstance(node, c.QuestStatus) and (node.quest not in self.quests or
                            not set(node.states) <= set(self.quests[node.quest].states)):
                        raise ValueError("objective_quest")
                    if isinstance(node, c.Facts) and not set(node.facts) <= self.facts.keys():
                        raise ValueError("objective_facts")
                    for kind, attr, values in ((c.SourceState, "source", self.item_sources),
                            (c.EncounterStatus, "encounter", self.encounters),
                            (c.CacheStatus, "cache", self.caches), (c.Attempted, "attempt", attempts)):
                        if isinstance(node, kind) and getattr(node, attr) not in values:
                            raise ValueError("objective_reference")

    def _encounter_locations(self, encounter_id) -> set[str]:
        encounter = self.encounters[encounter_id]
        return {encounter.location, *getattr(encounter, "noise_locations", ())}

    def _needs_hero(self, result) -> bool:
        for e in result.effects:
            if isinstance(e, c2.HERO_EFFECTS):
                return True
            if isinstance(e, c2.DisarmTrap):
                method = next(m for m in self.traps[e.trap].disarm if m.id == e.method)
                if isinstance(method, c2.ToolCheckDisarm):
                    return True
        return False

    def _noise_warning(self, result, state):
        for e in result.effects:
            if isinstance(e, c2.ForceContainer):
                noise = self.containers[e.container].force.noise
                if noise and state.encounters[noise.encounter] == "unresolved":
                    return noise.warning
        return None

    def _crossing_warning(self, state, traps):
        for trap in traps:
            if trap.warning and trap.warning.tier in state.traps[trap.id].found:
                return trap.warning.text
        return None

    def _start_encounter(self, work, encounter_id):
        from adventure.district_combat import build_arena
        from game_botanical_scene_elapsed import prepare_native_combat_start
        prepare_native_combat_start(self, work, encounter_id)
        state = work.state
        state.active_encounter = encounter_id
        state.mode = "combat"
        work.game = build_arena(self.program, state, work.rng, lambda key: self.texts[key].text, work=work)
        work.game._bind_revival_authority(work.game.consumable_stock.characters,
            elapsed_rounds=state.elapsed_rounds, corpse_stamps=state.native_corpse_stamps)
        if any(row.location == state.location for row in self.program.measured_scenes):
            from game_botanical_scene_runtime import bind_scene_runtime
            bind_scene_runtime(work.game, self.program, work)
            # Bind the declared objects before Initiative can project or use them.
            from adventure.botanical_scene_positions import _source
            from game_authored_object_measured import (MeasuredObjectPlacement,
                bind_measured_authored_objects)
            from adventure.botanical_object_burning import bind_authored_object_burning
            context = work.game.botanical_context
            _, _, declarations = _source(self.program, state, context.location,
                context.encounter_id, context.geometry)
            placements = {row.object: MeasuredObjectPlacement(
                object_id=row.object, location_id=row.location, encounter_id=row.encounter,
                position=(row.position.x, row.position.y),
                **{key: getattr(row, key) for key in ('footprint_w', 'footprint_h',
                    'support_feet', 'foot_feet', 'body_feet', 'solid', 'cover_degree',
                    'target_sample_offset_feet')}) for row in declarations}
            bind_measured_authored_objects(work.game, self.program, state, placements)
            bind_authored_object_burning(work.game, self.program, work)
        from game_botanical_scene_elapsed import bind_native_combat_resources
        bind_native_combat_resources(self.program, work, work.game, starting=True)
        state.dialogue_actor = None

    def _concession(self, state, game):
        """Accept defeat: this encounter's package declares it and no party member
        has HP above 0 in the live arena (death rules are unchanged)."""
        if state.mode != "combat" or game is None or state.active_encounter is None:
            return None
        owner = self.program.owner[state.active_encounter]
        package = next(p for p in self.packages if p.id == owner)
        offer = getattr(package.ir, "accept_defeat", None)
        if offer is None:
            offer = next((p.ir.accept_defeat for p in self.packages
                          if getattr(getattr(p.ir, "accept_defeat", None), "scope", None) == "campaign"), None)
        if offer is None:
            return None
        if any(game.units[key].hp > 0 for key in state.party.units if key in game.units):
            return None
        return offer

    def _transaction(self, revision: int, mutate: Callable[[Work], None], *, rest_choice: bool = False,
                     optional: bool = False, answers: list | None = None, resume: bool = False, revival_choice: bool = False,
                     staged_round=None, object_round_finish=None) -> d.View:
        with self._lock:
            if type(revision) is not int or revision != self._work.state.revision:
                raise IntentError("stale_revision")
            self._before_intent()
            if self._work.revival_game is not None and not revival_choice:
                raise IntentError('Finish the pending spirit decision first.')
            if self._pending_check is not None and not resume:
                raise IntentError("pending_check_requires_decision")
            staged = None
            object_stage = False
            if staged_round is None:
                work = deepcopy(self._work)
            else:
                # Only the exact server-held round may supply its accepted Work.
                # The client submits IDs/actions, never State, owner or a frame.
                from adventure.district_object_round import ObjectActionRound
                object_stage = type(staged_round) is ObjectActionRound
                if object_stage:
                    if (staged_round is not getattr(self, '_pending_object_round', None)
                            or mutate is not getattr(self, '_object_round_finish_mutate', None)
                            or staged_round.native is None or staged_round.baseline is not self._work
                            or staged_round.work.state.revision != revision
                            or staged_round.work.state.instance_id != self._work.state.instance_id):
                        raise IntentError('actual_pending_measured_object_round_required')
                    staged_round.require_baseline(self)
                    self._guard(self.actions[staged_round.action_id],self._work.state)
                elif (staged_round is not getattr(self, '_pending_quiet_cast', None)
                        or mutate is not getattr(self, '_quiet_cast_finish_mutate', None)
                        or staged_round.base_revision != revision
                        or staged_round.work.state.instance_id != self._work.state.instance_id):
                    raise IntentError('actual_pending_quiet_cast_required')
                staged = staged_round.clone(self)
                work = staged.work
            def clear_intent_output(target):
                target.revived_this_intent = set()
                target.state.messages = []
                target.notes = []
                target.operation_target = None
                if not rest_choice:
                    target.state.short_rest_heroes = []

            if staged is None:
                clear_intent_output(work)
            previous_windows = {uid: (u.spell_rest_pending, u.hunter_rest_pending,
                                     u.mastery_rest_pending, u.spell_choice_revision)
                                for uid, u in work.state.party.units.items()}
            def source_mutate(target):
                from game_botanical_scene_elapsed import native_elapsed_transaction
                from game_botanical_quiet import quiet_geometry_owner
                if staged is not None:
                    if target is not staged.work:
                        raise IntentError('actual_pending_measured_object_round_required'
                            if object_stage else 'actual_pending_quiet_cast_required')
                    with staged_round.scope(self, staged, retain=False):
                        clear_intent_output(target)
                        return mutate(target)
                def object_finish_mutate():
                    clear_intent_output(target)
                    if optional:
                        from adventure.district_checks import run_optional
                        return run_optional(target,mutate,answers or [])
                    return mutate(target)
                with native_elapsed_transaction(self, target,object_round_finish=object_round_finish):
                    if target.state.mode == 'explore':
                        with quiet_geometry_owner(target, self.program, session=self):
                            if object_round_finish is not None:
                                return object_finish_mutate()
                            return mutate(target)
                    if object_round_finish is not None:
                        return object_finish_mutate()
                    return mutate(target)
            if optional:
                from adventure.district_checks import run_optional, signature, decision
                from tactical_checks import AwaitCheck
                try:
                    if object_round_finish is not None:
                        source_mutate(work)
                    else:
                        run_optional(work, source_mutate, answers or [])
                except AwaitCheck as awaiting:
                    self._pending_check = CheckReplay(mutate, answers or [], signature(awaiting),
                                                      decision(awaiting), rest_choice)
                    return self.view()  # The speculative Work and RNG are discarded.
            else:
                source_mutate(work)
            for key, record in work.state.party.records.items():
                # BM20: the record mirrors its durable unit's Hit Point maximum
                # reduction at every commit (combat, rests, advancement).
                unit = work.state.party.units.get(key)
                if unit is not None:
                    record.hp_max_reduction = unit.hp_max_reduction
            if work.state.mode == 'explore':
                # Exploration has no movement economy (Rules Glossary â†’ Prone): a
                # conscious hero stands in every committed exploration state, e.g.
                # after stable recovery or healing time. district_services is
                # v3-frozen; this released commit point covers all its callers.
                for unit in work.state.party.units.values():
                    if unit.id not in work.revived_this_intent:
                        stand_outside_combat(unit)
            if not rest_choice:
                for uid, (spells, hunter, mastery, old_revision) in previous_windows.items():
                    unit = work.state.party.units[uid]
                    same_window = unit.spell_choice_revision == old_revision
                    if spells and same_window:
                        unit.spell_rest_pending = False
                        unit.spell_choice_revision += 1
                    if hunter:
                        unit.hunter_rest_pending = False
                    if mastery and unit.mastery_rest_pending and same_window:
                        unit.mastery_rest_pending = False
                        unit.spell_choice_revision += 1
            work.state.revision = revision + 1
            from game_c5_revivify_quiet_scene import seal_quiet_scene_revival
            seal_quiet_scene_revival(work, self.program)
            # Resolve the complete outgoing view before publishing, too.
            view = self._view(work.state.model_copy(deep=True), work.game)
            self._publishing_work = work
            try:
                self._before_publish(work)
            finally:
                self._publishing_work = None
            self._work = work
            self._pending_check = None
            return view

    def _before_publish(self, work: Work) -> None:
        """Campaign integrations commit durable state before publishing this Work."""

    def _before_intent(self) -> None:
        """Campaign integrations reject stale owners before speculative decisions."""

    def decide_check(self, decision_id: str, option: str, *, expected_revision: int) -> d.View:
        with self._lock:
            pending = self._pending_check
            if pending is None or pending.view.id != decision_id:
                raise IntentError("stale_check_decision")
            if option not in {"use", "skip"}:
                raise IntentError("unsupported_check_answer")
            return self._transaction(expected_revision, pending.mutate, optional=True, resume=True,
                rest_choice=pending.rest_choice, answers=[*pending.answers, (pending.signature, option)])

    def cancel(self, *, expected_revision: int) -> d.View:
        with self._lock:
            if type(expected_revision) is not int or expected_revision != self._work.state.revision:
                raise IntentError("stale_revision")
            self._before_intent()
            self._pending_check = None
            return self.view()

    def _condition(self, value, state, *, work=None):
        return condition(value, state, self.program, work.operation_target if work is not None else None)

    def _exploring(self, state: d.State):
        if state.mode != "explore" or not any(services.eligible(state, uid) for uid in state.party.units):
            raise IntentError("eligible_exploration_party_required")

    def _guard(self, action: c.Action, state: d.State, *, callback: bool = False):
        if callback:
            if state.mode != "explore" or state.active_encounter != action.encounter:
                raise IntentError("invalid_combat_callback_context")
        else:
            self._exploring(state)
        here = self._encounter_locations(action.encounter) if callback else {action.location}
        if state.location not in here or not self._condition(action.requires, state):
            raise IntentError("action_unavailable")
        if (action.trigger == "combat_resolved") != callback:
            raise IntentError("engine_callback_only")
        if action.once and action.id in state.used_actions:
            raise IntentError("action_already_used")
        if isinstance(action.resolution, c.SkillCheck) and action.resolution.attempt in state.attempts:
            raise IntentError("check_already_attempted")

    def _preflight(self, result: c.Result, state: d.State, *, combat: bool = False):
        # Every intrinsic prerequisite uses the SAME pre-action snapshot.
        for e in result.effects:
            if isinstance(e, c.Transition):
                if state.quests[e.quest] not in e.from_states or state.quests[e.quest] in self.quests[e.quest].terminal:
                    raise IntentError("quest_transition_rejected")
            elif isinstance(e, c.Reward) and e.event in state.claimed_rewards:
                raise IntentError("reward_already_claimed")
            elif isinstance(e, c.RevealSource) and state.sources[e.source].status != "hidden":
                raise IntentError("source_already_revealed")
            elif isinstance(e, c.TakeSource) and state.sources[e.source].status != "available":
                raise IntentError("source_not_available")
            elif isinstance(e, c.ConsumeSource):
                source = state.sources[e.source]
                if source.status != "carried" or source.carrier not in state.party.records:
                    raise IntentError("source_not_carried")
            elif isinstance(e, c.InspectCache):
                cache = state.caches[e.cache]
                if cache.attempted or self.caches[e.cache].location != state.location:
                    raise IntentError("cache_attempt_unavailable")
            elif isinstance(e, c.StartEncounter | c.ResolveEncounter):
                if state.encounters[e.encounter] != "unresolved":
                    raise IntentError("encounter_already_resolved")
                here = (self._encounter_locations(e.encounter) if combat
                        else {self.encounters[e.encounter].location})
                if state.location not in here:
                    raise IntentError("encounter_wrong_location")
                event = self.encounters[e.encounter].reward_event
                if event in state.claimed_rewards:
                    raise IntentError("encounter_reward_already_claimed")
                if isinstance(e, c.ResolveEncounter) and e.method == "combat" and not combat:
                    raise IntentError("engine_callback_only")
            elif isinstance(e, c2.SearchTrap | c2.DisarmTrap):
                trap = self.traps[e.trap]
                if not devices.trap_accessible(self.program, trap, state.location):
                    raise IntentError("trap_not_here")
                if trap.discovery.requires_light and not services.has_light(state, 0):
                    raise IntentError("insufficient_carried_light")
                if isinstance(e, c2.DisarmTrap):
                    method = next(m for m in trap.disarm if m.id == e.method)
                    if state.traps[e.trap].status != "armed":
                        raise IntentError("trap_not_armed")
                    if method.requires_tier not in state.traps[e.trap].found:
                        raise IntentError("trap_not_found")
                    living = [state.party.records[k] for k in state.party.records if services.eligible(state, k)]
                    if isinstance(method, c2.ItemClassDisarm) and not any(
                            devices._carries_class(r, method.classes) for r in living):
                        raise IntentError("disarm_item_required")
                    if isinstance(method, c2.ConsumeItemDisarm) and not any(
                            devices.count(r, method.item) >= method.quantity for r in living):
                        raise IntentError("disarm_item_required")
                    if isinstance(method, c2.ToolCheckDisarm) and not any(
                            devices.count(r, method.tool) for r in living):
                        raise IntentError("disarm_tool_required")
            elif isinstance(e, c2.PickLock | c2.ForceContainer | c2.TakeContainer):
                box, record = self.containers[e.container], state.containers[e.container]
                if box.location != state.location:
                    raise IntentError("container_not_here")
                if box.requires_light and not services.has_light(state, 0):
                    raise IntentError("insufficient_carried_light")
                if isinstance(e, c2.TakeContainer):
                    if record.status != "open" or record.taken:
                        raise IntentError("container_contents_unavailable")
                elif record.status != "locked":
                    raise IntentError("container_not_locked")
                if (isinstance(e, c2.PickLock | c2.ForceContainer) and box.contents_policy == "granted_on_open"
                        and devices.receiver(state, self.program, box, None) is None):
                    raise IntentError("no_capacity")
                if isinstance(e, c2.PickLock) and not any(
                        devices.count(state.party.records[k], box.lock.tool)
                        for k in state.party.records if services.eligible(state, k)):
                    raise IntentError("lock_tool_required")
            elif isinstance(e, c2.UseService):
                service = self.services[e.service]
                if service.location != state.location:
                    raise IntentError("service_not_here")
                if state.party.currency_gp < service.price_gp:
                    raise IntentError("insufficient_gold")

    def _reward(self, state: d.State, event_id: str, variant_id: str):
        if event_id in state.claimed_rewards:
            raise IntentError("reward_already_claimed")
        event = self.rewards[event_id]
        variant = next(v for v in event.variants if v.id == variant_id)
        state.claimed_rewards[event_id] = variant_id  # Includes zero-XP/zero-gp claims.
        records = list(state.party.records.values())
        each, state.party.xp_remainder = divmod(variant.party_xp + state.party.xp_remainder, len(records))
        gold, remainder = divmod(variant.gp, len(records))
        state.party.currency_gp += variant.gp
        for index, record in enumerate(records):
            record.xp += each
            record.gold_gp += gold + (1 if index < remainder else 0)

    def _effects(self, work: Work, result: c.Result, hero: str | None):
        state = work.state
        for e in result.effects:
            if isinstance(e, c.SetFlag):
                state.flags[e.flag] = e.value
            elif isinstance(e, c.Learn):
                state.facts.add(e.fact)
            elif isinstance(e, c2.SetCampaignFact):
                state.campaign_facts.add(e.fact)
            elif isinstance(e, c2.SearchTrap):
                devices.search(state, self.program, e.trap, work.rng)
            elif isinstance(e, c2.DisarmTrap):
                if not devices.disarm(state, self.program, e.trap, e.method, hero, work.rng):
                    state.messages.append(self.traps[e.trap].trigger_message)
            elif isinstance(e, c2.PickLock):
                box = self.containers[e.container]
                armed = box.trap and state.traps[box.trap].status == "armed"
                devices.pick_lock(state, self.program, e.container, hero, work.rng)
                if armed:
                    state.messages.append(self.traps[box.trap].trigger_message)
            elif isinstance(e, c2.ForceContainer):
                encounter = devices.force(state, self.program, e.container)
                if encounter and state.mode == "explore":
                    self._start_encounter(work, encounter)
            elif isinstance(e, c2.TakeContainer):
                devices.take_contents(state, self.program, e.container, hero)
            elif isinstance(e, c2.UseService):
                devices.use_service(state, self.program, e.service, hero)
            elif isinstance(e, c.Transition):
                state.quests[e.quest] = e.to_state
            elif isinstance(e, c.Reward):
                self._reward(state, e.event, e.variant)
            elif isinstance(e, c.RevealSource):
                state.sources[e.source].status = "available"
            elif isinstance(e, c.TakeSource):
                services.take_source(state, self.program, e.source, hero)
            elif isinstance(e, c.ConsumeSource):
                state.sources[e.source] = d.Source(status="consumed")
            elif isinstance(e, c.InspectCache):
                services.inspect_cache(state, self.program, e.cache, work.rng)
            elif isinstance(e, c.StartEncounter):
                self._start_encounter(work, e.encounter)
            elif isinstance(e, c.ResolveEncounter):
                self._resolve_encounter(work, e.encounter, e.method)
            else:
                raise TypeError(f"unsupported_effect:{type(e).__name__}")

    def execute(self, action_id: str, *, expected_revision: int, hero: str | None = None,
                confirmed: bool = False, operation_intent: c6.HeroOperationIntent | None = None) -> d.View:
        # Captured once outside the replay closure, never regenerated by AwaitCheck.
        operation_id = str(uuid4())
        def mutate(work):
            action = self.actions.get(action_id)
            if action is None:
                raise IntentError("unknown_action")
            state = work.state
            self._guard(action, state)
            nav = self.runtime_bindings.navigation.get(action.id)
            if isinstance(nav, d.OpenDocument) and not self.document_available(nav.document, state):
                raise IntentError("document_unavailable")
            if action.confirmation and confirmed is not True:
                raise IntentError("confirmation_required")
            resolution = action.resolution
            if isinstance(resolution, c6.HeroOperation):
                intent = operation_intent or c6.HeroOperationIntent(hero_id=hero)
                if not isinstance(intent, c6.HeroOperationIntent) or intent.transaction_id is not None:
                    raise IntentError('server_operation_begin_required')
                if hero is not None and intent.hero_id != hero:
                    raise IntentError('operation_hero_mismatch')
                work.operation_transaction_id = operation_id
                handler = self._operation_handlers.get(action.id)
                if handler is None:
                    raise IntentError('operation_consumer_missing')
                target = None
                if isinstance(resolution.operation, c6.FreeRetainedWeb):
                    web = state.monster_webs.get(intent.object_id)
                    if (web is not None and web.hp > 0 and web.location == state.location
                            and web.encounter == resolution.operation.encounter):
                        target = (web.encounter, intent.object_id)
                settled = handler(work, resolution, intent)
                if (not isinstance(settled, c6.OperationSettlement)
                        or settled.transaction_id != operation_id or not settled.completed):
                    raise IntentError('operation_not_settled')
                work.operation_target = target
                result = resolution.success if settled.succeeded else resolution.failure
                roll = None
            elif isinstance(resolution, c.SkillCheck):
                if hero is None or not services.eligible(state, hero):
                    raise IntentError("eligible_selected_hero_required")
                roll = services.roll_check(state, work.rng, hero, resolution.skill, resolution.dc)
                result = resolution.success if roll.success else resolution.failure
            else:
                roll = None
                result = resolution.result
            self._preflight(result, state)
            if self._needs_hero(result) and (hero is None or not services.eligible(state, hero)):
                raise IntentError("eligible_selected_hero_required")
            lit = [e for e in result.effects if isinstance(e, c.InspectCache)
                   or isinstance(e, c2.SearchTrap | c2.DisarmTrap) and self.traps[e.trap].discovery.requires_light
                   or isinstance(e, c2.PickLock | c2.ForceContainer | c2.TakeContainer)
                   and self.containers[e.container].requires_light]
            if lit and not services.has_light(state, action.duration_rounds):
                raise IntentError("insufficient_carried_light")
            forcing = any(isinstance(e, c2.ForceContainer) for e in result.effects)
            if self._noise_warning(result, state) and confirmed is not True:
                raise IntentError("confirmation_required")
            if forcing or any(isinstance(e, c.StartEncounter) for e in result.effects):
                # Precombat checkpoint before the triggering commit, including a
                # fight a declared noise may start after the forcing time passes.
                from game_botanical_quiet import current_quiet_geometry_owner
                quiet = current_quiet_geometry_owner(work, self.program)
                checkpoint_state = (quiet.portable_state() if quiet is not None
                                    else state.model_copy(deep=True))
                work.checkpoint = (checkpoint_state, work.rng.getstate())
            if roll:
                state.attempts[resolution.attempt] = roll
            if forcing:
                self._elapse_action(work, action)
                if state.mode == "explore":
                    self._effects(work, result, hero)
            else:
                self._effects(work, result, hero)
                self._elapse_action(work, action)
            self._complete_action(action, state)
            # Engine notes (a trap firing) precede the action's own result messages.
            state.messages = [*state.messages,
                              *(m.text for m in result.messages if self._condition(m.when, state, work=work))]
            if state.mode == "explore":
                state.dialogue_actor = action.speaker
                nav = self.runtime_bindings.navigation.get(action.id)
                if isinstance(nav, d.Dismiss):
                    state.dialogue_actor = None
                elif isinstance(nav, d.OpenDocument):
                    state.open_document = nav.document
                # ReturnRoot intentionally retains current speaker, then the view
                # recomposes its eligible scenes against committed quest state.
        return self._transaction(expected_revision, mutate, optional=True)

    def _elapse_action(self, work, action):
        services.elapse(work.state, action.duration_rounds, work.rng, program=self.program, work=work)

    def travel(self, route_id: str, *, expected_revision: int, confirmed: bool = False) -> d.View:
        def mutate(work):
            state = work.state
            self._exploring(state)
            route = self.routes.get(route_id)
            if route is None or state.location not in {route.start, route.end} or not self._condition(route.requires, state):
                raise IntentError("route_unavailable")
            if any(web.hp > 0 and web.location == state.location for web in state.monster_webs.values()):
                raise IntentError("campaign_web_departure")
            traps = devices.armed_route_traps(self.program, state, route_id)
            if self._crossing_warning(state, traps) and confirmed is not True:
                raise IntentError("confirmation_required")
            prev_location = state.location
            dest_location = route.end if state.location == route.start else route.start
            from adventure import district_w5_spells
            travel_rounds = district_w5_spells.planar_ally_travel_rounds(
                self, state, prev_location, dest_location, route.duration_rounds
            )
            services.elapse(state, travel_rounds, work.rng, program=self.program, work=work)
            for trap in traps:
                if state.mode != "explore":
                    break
                # Declared exploration adaptation: the whole party crosses
                # together inside the cone; the trap rearms after each crossing.
                devices.trigger(state, self.program, trap,
                                [key for key in state.party.units if not state.party.units[key].dead], work.rng)
                state.messages.append(trap.trigger_message)
                exhausted = getattr(trap, "exhausted_message", None)
                if exhausted is not None and state.traps[trap.id].status == "inert":
                    state.messages.append(exhausted)  # v5: the firing that emptied it.
            from game_botanical_quiet import current_quiet_geometry_owner, refuse_airborne_departure
            refuse_airborne_departure(state)
            spatial = current_quiet_geometry_owner(work, self.program)
            if spatial is not None:
                spatial.close(success=True)
            state.location = dest_location
            from adventure.district_w4 import clear_location_shelters
            clear_location_shelters(state)
            district_w5_spells.on_location_change(self, state, prev_location, state.location)
            state.known_locations.add(state.location)
            from adventure.botanical_scene_positions import first_scene_receipt, first_native_scene_receipt
            # Obtain both genuine pure returns before installing either row.
            spatial_receipt = first_scene_receipt(self.program, state)
            native_receipt = first_native_scene_receipt(self.program, state)
            if spatial_receipt is not None and state.location not in state.scene_positions:
                state.scene_positions[state.location] = spatial_receipt
            if native_receipt is not None and state.location not in state.native_scene_receipts:
                state.native_scene_receipts[state.location] = native_receipt
            state.visited_locations.add(state.location)
            state.dialogue_actor = state.open_document = None
        return self._transaction(expected_revision, mutate, optional=True)

    def talk(self, actor_id: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            state = work.state
            self._exploring(state)
            if actor_id not in self._view(state.model_copy(deep=True)).speakers:
                raise IntentError("speaker_unavailable")
            # v2 greeting transitions: selected on the pre-talk snapshot, then
            # preflighted and committed together with the dialogue selection.
            scenes = [scene for scene in self.program.scenes
                      if scene.location == state.location and scene.speaker == actor_id
                      and self._condition(scene.requires, state)]
            greeting = [t for scene in scenes for t in getattr(scene, "on_talk", [])]
            introductions = [scene.greeting for scene in scenes
                             if getattr(scene, "greeting", None) is not None
                             and not state.flags[scene.greeting.seen_flag]]
            result = c8.Result(effects=greeting)
            self._preflight(result, state)
            self._effects(work, result, None)
            for intro in introductions:
                state.flags[intro.seen_flag] = True
                state.messages.append(intro.text)
            state.dialogue_actor = actor_id
            state.open_document = None
        return self._transaction(expected_revision, mutate)

    def document_available(self, document_id: str, state: d.State) -> bool:
        doc = self.documents.get(document_id)
        return bool(doc is not None
                    and (getattr(doc, "portable", False) or doc.location == state.location)
                    and (not isinstance(doc, c3.Document) or self._condition(doc.available_when, state)))

    def read_document(self, document_id: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            if not isinstance(self.documents.get(document_id), c3.Document) or not self.document_available(document_id, work.state):
                raise IntentError("document_unavailable")
            work.state.open_document = document_id
        return self._transaction(expected_revision, mutate)

    def _authored_collection_actions(self, container_id):
        if not any(obj.container == container_id for obj in self.program.authored_objects):
            return ()
        return tuple(action.id for action in self.program.actions
            if action.trigger == 'player' and isinstance(action.resolution, c.Fixed)
            and any(isinstance(effect, c2.TakeContainer) and effect.container == container_id
                    for effect in action.resolution.result.effects))

    def collect_container(self, container_id: str, hero: str, *, expected_revision: int) -> d.View:
        authored = self._authored_collection_actions(container_id)
        if authored:
            if len(authored) != 1:
                raise IntentError('choose_authored_container_action')
            return self.execute(authored[0], hero=hero, expected_revision=expected_revision)
        def mutate(work):
            self._exploring(work.state)
            devices.take_contents(work.state, self.program, container_id, hero)
        return self._transaction(expected_revision, mutate)

    def close_document(self, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            if work.state.open_document is None:
                raise IntentError("no_open_document")
            work.state.open_document = None
        return self._transaction(expected_revision, mutate)

    def transfer_source(self, source: str, hero: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.transfer_source(work.state, self.program, source, hero)
        return self._transaction(expected_revision, mutate)

    def leave_source(self, source: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.leave_source(work.state, self.program, source)
        return self._transaction(expected_revision, mutate)

    def collect_cache(self, cache: str, *, expected_revision: int, hero: str | None = None) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.collect_cache(work.state, self.program, cache, hero)
        return self._transaction(expected_revision, mutate)

    def light(self, operation: str, hero: str, item: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.light_control(work.state, self.program, operation, hero, item, work.rng, work=work)
        return self._transaction(expected_revision, mutate, optional=True)

    def rest_profile(self, state: d.State):
        """This location's rest profile (or active Rope Trick/Tiny Hut shelter), or None while a v5 `requires` condition fails."""
        profile = self.locations[state.location].rest
        requires = getattr(profile, "requires", None)
        if profile is not None and requires is not None and not self._condition(requires, state):
            profile = None
        if profile is None:
            from adventure.district_w4 import shelter_rest_profile
            return shelter_rest_profile(state, self.program)
        return profile

    def rest(self, kind: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            profile = self.rest_profile(work.state)
            if profile is None:
                raise IntentError("rest_unavailable")
            services.rest(work.state, self.program, kind, work.rng, work=work, profile=profile)
        return self._transaction(expected_revision, mutate, rest_choice=True, optional=True)

    def collect_salvage(self, encounter: str, item: str, *, expected_revision: int, hero: str | None = None) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.collect_salvage(work.state, self.program, encounter, item, hero)
        return self._transaction(expected_revision, mutate)

    def spend_rest_die(self, hero: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.spend_rest_die(work.state, hero, work.rng)
        return self._transaction(expected_revision, mutate, rest_choice=True)

    def arcane_rest(
        self, hero: str, first: int, second: int,
        third: int = 0, fourth: int = 0, fifth: int = 0,
        *, expected_revision: int,
    ) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.arcane_rest(work.state, hero, first, second, third, fourth, fifth)
        return self._transaction(expected_revision, mutate, rest_choice=True)

    def sorcerous_restoration(self, hero: str, amount: int, *, expected_revision: int) -> d.View:
        """Sorcerous Restoration p66, rules/SRD_CC_v5.2.pdf; actual rest window."""
        def mutate(work):
            self._exploring(work.state)
            services.sorcerous_restoration(work.state, hero, amount)
        return self._transaction(expected_revision, mutate, rest_choice=True)

    def finish_rest(self, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.finish_rest(work.state)
        return self._transaction(expected_revision, mutate, rest_choice=True)

    def heal(self, hero: str, ability: str, target: str, *, expected_revision: int,
             slot_level: int | None = None) -> d.View:
        """BM18 exploration healing; one round passes, so death saves may ask Use/Skip."""
        from adventure import district_healing as healing

        def mutate(work):
            self._exploring(work.state)
            in_region = bool(hasattr(self, "active_regional_arc") and self.active_regional_arc() != "none")
            lighting = "bright" if in_region else self.locations[work.state.location].lighting
            outcome = healing.heal(work.state, lighting, hero, ability, target, work.rng, program=self.program, work=work,
                                    slot_level=slot_level)
            work.notes = [outcome.line]
        return self._transaction(expected_revision, mutate, optional=True)

    def cast_utility(
        self,
        hero: str,
        spell: str,
        *,
        mode: str = "slot",
        target: str | None = None,
        confirmed: bool = False,
        expected_revision: int,
    ) -> d.View:
        """W4 exploration utility and ritual spells for district campaigns."""
        from adventure import district_w4

        def mutate(work):
            self._exploring(work.state)
            line = district_w4.cast(self, work, hero, spell, mode=mode, target=target, confirmed=confirmed)
            work.notes = [line]
        return self._transaction(expected_revision, mutate, optional=True)

    def level_up(self, action: LevelUpAction, *, expected_revision: int) -> d.View:
        from adventure.district_progression import level_up
        return self._transaction(expected_revision, lambda work: level_up(work.state, action),
                                 rest_choice=True)

    def choose_spells(self, action: SpellChoicesAction, *, expected_revision: int) -> d.View:
        from adventure.district_progression import choose_spells
        return self._transaction(expected_revision, lambda work: choose_spells(work.state, action),
                                 rest_choice=True)

    def equip(self, hero: str, slot: str, item: str | None, *, expected_revision: int, preset: int = 0) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            services.equip_gear(work.state, self.program, hero, slot, item, preset, work=work)
        return self._transaction(expected_revision, mutate)

    def transfer_gear(self, sender: str, recipient: str, item: str, *, expected_revision: int,
                      quality=None) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            record = work.state.party.records.get(sender)
            has_charged = record is not None and any(
                s.id == item and s.qty > 0 and s.charges is not None for s in record.carried
            )
            if quality is not None or has_charged or (record is not None and devices.count(record, item, 'dax')):
                devices.transfer(work.state, self.program, sender, recipient, item, quality)
            else:
                services.transfer_gear(work.state, self.program, sender, recipient, item, work=work)
        return self._transaction(expected_revision, mutate)

    def combat(self, action: GameAction, *, expected_revision: int) -> d.View:
        def mutate(work):
            from adventure.district_combat import resolved, collect_aftermath, refresh_equipment
            state, game = work.state, work.game
            if state.mode != "combat" or game is None:
                raise IntentError("no_active_combat")
            before = game.round_number
            was_over = game.combat_over
            if getattr(game, '_authored_object_owner', None) is not None:
                from dataclasses import replace
                game._authored_object_owner = replace(game._authored_object_owner,
                    program=self.program, state=state)
                from adventure.botanical_object_burning import bind_authored_object_burning
                bind_authored_object_burning(game, self.program, work)
            if game.botanical_context is not None:
                game.bind_monster_web_state(self.program, state)
            if any(row.location == state.location for row in self.program.measured_scenes):
                from game_botanical_scene_runtime import bind_scene_runtime
                bind_scene_runtime(game, self.program, work)
            from game_botanical_scene_elapsed import (bind_native_combat_resources,
                observe_native_combat_action, complete_native_combat_action)
            bind_native_combat_resources(self.program, work, game)
            observe_native_combat_action(game)
            from game_c5_revivify_inventory_delta import revival_dispatch
            with revival_dispatch(work, self.program, game):
                game.apply(action)
            rounds = max(0, game.round_number - max(1, before))
            if game.combat_over and not was_over and game.round_number:
                rounds += 1  # Final partial round exactly once, not on each playback ack.
                game._aid_finish_elapsed_round(state.elapsed_rounds + rounds)
            complete_native_combat_action(game, rounds)
            services.elapse(state, rounds, work.rng, combat=True, program=self.program, work=work)
            refresh_equipment(state, game)
            if not resolved(game):
                return
            encounter_id = state.active_encounter
            collect_aftermath(self.program, state, game, work=work)
            if state.mode != "defeated":
                callback = next(a for a in self.program.actions if a.trigger == "combat_resolved"
                                and a.encounter == encounter_id)
                self._guard(callback, state, callback=True)
                result = callback.resolution.result
                self._preflight(result, state, combat=True)
                self._effects(work, result, None)
                state.used_actions.add(callback.id)
                state.messages = [m.text for m in result.messages if self._condition(m.when, state, work=work)]
                state.active_encounter = None
            work.game = None
        return self._transaction(expected_revision, mutate)

    def restore_precombat(self, *, expected_revision: int) -> d.View:
        def mutate(work):
            if work.checkpoint is None or work.state.mode != "defeated":
                raise IntentError("defeat_checkpoint_required")
            checkpoint = work.checkpoint
            state, rng = work.checkpoint
            work.state = state.model_copy(deep=True)
            work.rng.setstate(rng)
            work.game = None
            work.checkpoint = None
            from game_botanical_scene_elapsed import adopt_native_checkpoint_restore
            adopt_native_checkpoint_restore(self, work, checkpoint)
        return self._transaction(expected_revision, mutate)

    def accept_defeat(self, *, expected_revision: int, confirmed: bool = False) -> d.View:
        """End this fight as a defeat and restore its precombat checkpoint."""
        def mutate(work):
            if self._concession(work.state, work.game) is None or work.checkpoint is None:
                raise IntentError("accept_defeat_unavailable")
            if confirmed is not True:
                raise IntentError("confirmation_required")
            checkpoint = work.checkpoint
            state, rng = work.checkpoint
            work.state = state.model_copy(deep=True)
            work.rng.setstate(rng)
            work.game = None
            work.checkpoint = None
            from game_botanical_scene_elapsed import adopt_native_checkpoint_restore
            adopt_native_checkpoint_restore(self, work, checkpoint)
        return self._transaction(expected_revision, mutate)

    def buy(self, shop: str, offer: str, hero: str, *, expected_revision: int) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            devices.buy(work.state, self.program, shop, offer, hero)
        return self._transaction(expected_revision, mutate)

    def sell(self, shop: str, hero: str, item: str, *, expected_revision: int, quality=None) -> d.View:
        def mutate(work):
            self._exploring(work.state)
            devices.sell(work.state, self.program, shop, hero, item, quality)
        return self._transaction(expected_revision, mutate)

    def barter(
        self,
        shop: str,
        hero: str,
        buy: list,
        sell: list,
        *,
        expected_revision: int,
        active_arc: str | None = None,
    ) -> d.View:
        from adventure import merchants
        def mutate(work):
            self._exploring(work.state)
            note = merchants.execute_barter(
                work.state, self.program, shop, hero, buy, sell, active_arc=active_arc
            )
            work.notes.append(note)
        return self._transaction(expected_revision, mutate)

    def attune(
        self,
        hero: str,
        item: str,
        operation: str = "attune",
        *,
        instance_id: str | None = None,
        expected_revision: int,
    ) -> d.View:
        from srd.magic_items import attune_item, unattune_item
        def mutate(work):
            self._exploring(work.state)
            record = work.state.party.records.get(hero)
            unit = work.state.party.units.get(hero)
            if record is None or unit is None or not services.eligible(work.state, hero):
                raise IntentError("eligible_selected_hero_required")
            if operation == "unattune":
                note = unattune_item(record, item, instance_id=instance_id)
            else:
                note = attune_item(record, item, instance_id=instance_id, unit=unit)
            gear.apply_stats(record, unit, record)
            work.notes.append(note)
        return self._transaction(expected_revision, mutate)

    def identify_item(
        self,
        hero: str,
        item: str,
        *,
        owner_hero: str | None = None,
        method: str = "short_rest",
        instance_id: str | None = None,
        expected_revision: int,
    ) -> d.View:
        from adventure.resources import ROUNDS_PER_HOUR
        from srd.magic_items import identify_item_stack
        def mutate(work):
            self._exploring(work.state)
            identifier = work.state.party.records.get(hero)
            id_unit = work.state.party.units.get(hero)
            owner_key = owner_hero or hero
            owner = work.state.party.records.get(owner_key)
            if identifier is None or id_unit is None or owner is None or not services.eligible(work.state, hero):
                raise IntentError("eligible_selected_hero_required")
            if method == "spell":
                if "identify" not in id_unit.granted_abilities and id_unit.class_kit not in {"wizard", "bard"}:
                    raise IntentError("identify_spell_unavailable")
                # Ritual casting (10 min = 100 rounds) or 1st-level slot if available
                if id_unit.spell_slots_1 > 0:
                    id_unit.spell_slots_1 -= 1
                else:
                    services.elapse(work.state, 100, work.rng, program=self.program, work=work)
            else:
                services.elapse(work.state, ROUNDS_PER_HOUR, work.rng, program=self.program, work=work)
            note = identify_item_stack(
                owner, item, instance_id=instance_id, method=method, identifier_name=identifier.name
            )
            gear.apply_stats(owner, work.state.party.units[owner_key], owner)
            work.notes.append(note)
        return self._transaction(expected_revision, mutate)

    def use_item(
        self,
        hero: str,
        item: str,
        *,
        target: str | None = None,
        instance_id: str | None = None,
        expected_revision: int,
    ) -> d.View:
        from srd.dice import Dice
        from srd.magic_items import use_exploration_item
        def mutate(work):
            self._exploring(work.state)
            note = use_exploration_item(
                work.state, hero, item, Dice(work.rng), target_id=target, instance_id=instance_id
            )
            work.notes.append(note)
        return self._transaction(expected_revision, mutate)

    def view(self, *, _state: d.State | None = None) -> d.View:
        with self._lock:
            state = self._work.state.model_copy(deep=True) if _state is None else _state
            view = self._view(state, self._work.game)
            if self._pending_check:
                view.pending_check = self._pending_check.view.model_copy(deep=True)
                view.actions, view.exits, view.speakers = [], [], []
            return view

    def _view(self, state: d.State, game=None) -> d.View:
        location = self.locations[state.location]
        description = self.description(state)
        paragraphs, choices, speakers = [], [], []
        text_ids, action_ids = {description.text_id}, set()
        rb = self.runtime_bindings
        rb_nav = rb.navigation
        for scene in self.program.scenes:
            if scene.location != state.location or not self._condition(scene.requires, state):
                continue
            if (scene.speaker and self._is_v8_owned(scene.id)
                    and state.actor_outcomes[scene.speaker] != 'alive'):
                continue
            if scene.speaker and state.actor_outcomes[scene.speaker] == "alive":
                if scene.speaker not in speakers:
                    speakers.append(scene.speaker)
            if scene.speaker != state.dialogue_actor and scene.speaker is not None:
                continue
            for ref in scene.paragraphs:
                if ref.text_id not in text_ids:
                    text_ids.add(ref.text_id)
                    paragraphs.append(self._text(ref))
            for key in scene.actions:
                if key in action_ids:
                    continue
                action = self.actions[key]
                try:
                    self._guard(action, state)
                    nav = rb_nav.get(key)
                    if isinstance(nav, d.OpenDocument) and not self.document_available(nav.document, state):
                        continue
                    if isinstance(action.resolution, c.Fixed):
                        self._preflight(action.resolution.result, state)
                except IntentError:
                    continue
                action_ids.add(key)
                warning = (self._noise_warning(action.resolution.result, state)
                           if isinstance(action.resolution, c.Fixed) else None)
                operation = getattr(action.resolution, 'operation', None)
                if isinstance(operation, c6.DamageAuthoredObject):
                    obj = self.authored_objects[operation.object]
                    force = self.containers[obj.container].force
                    if (state.encounters[obj.noise_encounter] == 'unresolved' and force and force.noise
                            and force.noise.encounter == obj.noise_encounter):
                        warning = force.noise.warning
                confirmation = warning or action.confirmation
                choices.append(d.Choice(id=key, label=self._text(action.label),
                    confirmation=self._text(confirmation) if confirmation else None,
                    room_map=isinstance(operation,
                        (c6.ApproachRetainedWeb, c6.DamageAuthoredObject, c6.FreeRetainedWeb)),
                    hero_required=isinstance(action.resolution, c.SkillCheck)
                                  or (isinstance(action.resolution, c6.HeroOperation)
                                      and isinstance(action.resolution.operation, c6.SelectedHero))
                                  or (isinstance(action.resolution, c.Fixed)
                                      and self._needs_hero(action.resolution.result))))
        exits = []
        if state.mode == "explore" and any(services.eligible(state, uid) for uid in state.party.units):
            web_blocked = any(
                web.hp > 0 and web.location == state.location
                for web in state.monster_webs.values()
            )
            blocked_reason = WEB_DEPARTURE_BLOCKED_REASON if web_blocked else None
            for route in self.program.routes:
                if state.location in {route.start, route.end} and self._condition(route.requires, state):
                    outgoing = state.location == route.start
                    warning = self._crossing_warning(state, devices.armed_route_traps(self.program, state, route.id))
                    exits.append(d.Exit(id=route.id, destination=route.end if outgoing else route.start,
                        label=self._text(route.outbound_label if outgoing else route.return_label),
                        duration_rounds=route.duration_rounds,
                        confirmation=self._text(warning) if warning else None,
                        blocked_reason=blocked_reason))
        return d.View(revision=state.revision, mode=state.mode, location=state.location,
            name=self._text(location.name), description=self._text(description), paragraphs=paragraphs,
            speakers=speakers if state.mode == "explore" else [], actions=choices, exits=exits,
            quests=[d.QuestView(id=q.id, title=self._text(q.title), objective=self._text(q.objective),
                status=state.quests[q.id], terminal=state.quests[q.id] in q.terminal,
                progress=[d.ObjectiveView(id=o.id, text=self._text(o.text), done=self._condition(o.done, state))
                          for o in rb.objectives.get(q.id, [])]) for q in self.program.quests
                    if q.id not in rb.quest_visibility or self._condition(rb.quest_visibility[q.id], state)],
            messages=[self._text(ref) for ref in state.messages], dialogue_actor=state.dialogue_actor,
            document=self._text(self.documents[state.open_document].text) if state.open_document else None,
            documents=[d.DocumentView(id=doc.id, text=self._text(doc.text)) for doc in self.program.documents
                       if isinstance(doc, c3.Document) and state.mode == "explore"
                       and self.document_available(doc.id, state)],
            containers=[d.ContainerView(id=box.id, name=self._text(box.name), gp=box.contents.gp,
                                        items=box.contents.items) for box in self.program.containers
                        if box.location == state.location and state.mode == "explore"
                        and state.containers[box.id].status == "open" and not state.containers[box.id].taken
                        and not self._authored_collection_actions(box.id)
                        and (not box.requires_light or services.has_light(state, 1))],
            currency_gp=state.party.currency_gp, elapsed_rounds=state.elapsed_rounds,
            accept_defeat=self._concession_choice(state, game), shop=self._shop_view(state))

    def description(self, state: d.State) -> c.TextRef:
        """An extender's matching v5 variant first, then the owner's variants and fallback."""
        location = self.locations[state.location]
        variants = [*self.description_overrides.get(location.id, ()), *location.description.variants]
        return next((v.text for v in variants if self._condition(v.when, state)), location.description.fallback)

    def _concession_choice(self, state, game):
        offer = self._concession(state, game)
        if offer is None:
            return None
        return d.Choice(id="accept_defeat", label=self._text(offer.label),
                        confirmation=self._text(offer.confirmation))

    def _shop_view(self, state):
        """Backend-owned prices; presentation only paints this list (BM14/BM15 + SRD 5.2.1)."""
        shop = next((s for s in self.program.shops if s.location == state.location), None)
        if shop is None or state.mode != "explore":
            return None
        from adventure import merchants
        return merchants.project_merchant_view(state, self.program, shop_id=shop.id, text_fn=self._text)


from adventure.district_v7_operations import DistrictV7OperationsMixin
from adventure.district_object_round import DistrictObjectRoundMixin
from adventure.district_quiet_cast import DistrictQuietCastMixin
from adventure.district_v8_operations import DistrictV8OperationsMixin
from adventure.district_document_study import DistrictDocumentStudyMixin


from game_botanical_quiet_movement import QuietMovementSessionMixin


class DistrictSession(DistrictQuietCastMixin, QuietMovementSessionMixin, DistrictObjectRoundMixin, DistrictDocumentStudyMixin, DistrictV8OperationsMixin, DistrictV7OperationsMixin, _DistrictSessionBase):
    """Actual object rounds and successor consumers precede inherited methods."""
    pass
