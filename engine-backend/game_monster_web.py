"""Native Giant Spider Web preparation, distinct from the Web spell.

Giant Spider p351, Saving Throws, Restrained and Breaking Objects,
rules/SRD_CC_v5.2.pdf; see NOTICE. Shared kind/status/storage/target hooks must
be installed separately. The actual State record is the sole Web HP owner.
"""
from __future__ import annotations

from dataclasses import dataclass
from contextvars import ContextVar
from copy import deepcopy
from typing import Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

from adventure.botanical_state import MonsterWebState, WebContactCell
from game_action_dispatch import DispatchResult
from game_botanical_creatures import MONSTER_WEB_USE, is_web_walker, monster_web_available
from game_playback import PendingCombat
from game_turn_effects import EncounterTurnContext, build_encounter_turn_context
from models import Unit, Vec3
from srd.dice import Dice
from srd.feature_rules import incapacitated
from srd.monsters_v6 import GIANT_SPIDER, block_for
from srd.status import damage_after_traits, remove_status, sync_status

if TYPE_CHECKING:
    from adventure.composition_current import Program
    from adventure.district_state import State


class MonsterWebObject(Unit):
    """Actual scenery projection; no independent HP or lifecycle authority."""
    kind: Literal['monster_web'] = 'monster_web'
    controller: Literal['scenery'] = 'scenery'
    creature_type: Literal['object'] = 'object'


class RegisteredWebSource(BaseModel):
    """Derived contact identity; never a durable timer or damage bag."""
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    id: str
    kind: Literal['monster_object']
    owner: str
    encounter: str
    location: str
    contact_cells: list[WebContactCell]
    conditions: tuple[Literal['restrained'], ...] = ('restrained',)


@dataclass(frozen=True)
class _WebContext:
    program: Program
    state: State
    encounter: str
    elapsed: int
    arena_round: int


_transaction_owner = ContextVar('monster_web_transaction_owner', default=None)


def _projection(key: str, row: MonsterWebState) -> MonsterWebObject:
    xs, ys = [c.x for c in row.contact_cells], [c.y for c in row.contact_cells]
    return MonsterWebObject(id=key, name='Web',
        position=Vec3(x=min(xs), y=min(ys), z=0),
        footprint_w=max(xs)-min(xs)+1, footprint_h=max(ys)-min(ys)+1,
        hp=row.hp, hp_max=GIANT_SPIDER.web.hit_points,
        armor_class=GIANT_SPIDER.web.armor_class,
        damage_vulnerabilities=list(GIANT_SPIDER.web.vulnerabilities),
        damage_immunities=list(GIANT_SPIDER.web.immunities),
        object_damageable=True, cover_degree='none', speed_feet=0,
        movement_max=0, movement_remaining=0, action_available=False,
        bonus_available=False, reaction_available=False, damage_dice=0,
        damage_modifier=0, recoverable_gear=[])


class MonsterWebMixin:
    """Use before the ordinary GameSession; bind again in every Work copy.

    Root owns actual installation, supported measured geometry, save validation,
    and the joint Attack-action round. Ordinary-grid preparation refuses heights.
    """

    def _intercept_monster_web_action(self, action, proceed):
        """Keep the actual Work owner through GameSession's optional replay.

        Invoked by `game_action_dispatch.dispatch_combat_action` before
        `@optional_checks`. The scoped reference is the caller's actual State,
        visible to normal validation and CAS. A speculative roll/error restores
        its native tables alongside the ordinary GameSession rollback; it never
        publishes a copied HP owner.
        """
        context = getattr(self, '_monster_web_context', None)
        if context is None:
            return DispatchResult.delegate()
        before = deepcopy((context.state.monster_webs, context.state.web_aftermath_positions))
        owner_rng = self.rng  # Work.rng is the existing authoritative stream.
        token = _transaction_owner.set((self, context))
        try:
            result = proceed()
            if getattr(self, '_tactical_resume', None) is not None:
                context.state.monster_webs, context.state.web_aftermath_positions = before
            return DispatchResult.handled(result)
        except Exception:
            context.state.monster_webs, context.state.web_aftermath_positions = before
            raise
        finally:
            owner_rng.setstate(self.rng.getstate())
            self.rng = owner_rng
            self._monster_web_context = context
            _transaction_owner.reset(token)

    def bind_monster_web_state(self, program: Program, state: State) -> None:
        from adventure.composition_current import Program
        from adventure.district_state import State
        from game import GameSession

        if not isinstance(self, GameSession) or not isinstance(program, Program) or not isinstance(state, State):
            raise ValueError('native_web_requires_actual_game')
        from game_botanical_scene_elapsed import require_native_timer,native_timer_location
        detached=require_native_timer(self)
        location=native_timer_location(self,state)
        encounter_id = self.arena_encounter_id
        encounter = next((e for e in program.encounters if e.id == encounter_id), None)
        if (state.package_id != program.id or encounter is None
                or location not in {encounter.location, *getattr(encounter, 'noise_locations', ())}
                or (detached is None and state.mode == 'combat' and state.active_encounter != encounter_id)
                or (detached is None and state.mode == 'combat' and state.encounters.get(encounter_id) != 'unresolved')
                or state.mode not in {'combat', 'explore'}):
            raise ValueError('native_web_actual_local_encounter_required')
        if detached is None and not set(state.party.units) <= self.units.keys():
            raise ValueError('native_web_actual_party_required')
        self._monster_web_context = _WebContext(program, state, encounter_id,
            state.elapsed_rounds, max(1, self.round_number))
        self._native_web_geometry()
        self.reconcile_monster_webs()

    def _resolve_web_encounter_context(
        self,
        *,
        encounter_context: EncounterTurnContext | None = None,
    ) -> EncounterTurnContext:
        """Resolve explicit encounter context holding a validated `_WebContext`."""
        explicit_web = encounter_context.web_context if encounter_context is not None else None
        if explicit_web is not None:
            web_ctx = explicit_web
        else:
            scoped = _transaction_owner.get()
            web_ctx = (
                scoped[1]
                if scoped is not None and scoped[0] is self
                else getattr(self, '_monster_web_context', None)
            )
        if not isinstance(web_ctx, _WebContext):
            raise ValueError('native_web_actual_transaction_binding_required')
        if encounter_context is not None:
            if encounter_context.encounter_id and encounter_context.encounter_id != web_ctx.encounter:
                raise ValueError('native_web_actual_record_owner_required')
            return EncounterTurnContext(
                encounter_id=web_ctx.encounter,
                round_number=encounter_context.round_number,
                botanical_context=encounter_context.botanical_context,
                underwater=encounter_context.underwater,
                web_context=web_ctx,
            )
        return build_encounter_turn_context(self, web_context=web_ctx)

    def _native_web_context(self, *, encounter_context: EncounterTurnContext | None = None) -> _WebContext:
        return self._resolve_web_encounter_context(encounter_context=encounter_context).web_context

    def _native_web_uses_measured_geometry(self) -> bool:
        if self.botanical_context is None:
            return False
        return (any(height != 0 for _, _, height in self.grid.heights)
            or any(u.position.z != 0 or u.movement_mode != 'ground' or u.flight_altitude_feet != 0
                   for u in self.units.values() if u.controller != 'scenery')
            or any(c.height_feet != 0 for _, row in self._native_web_rows()
                   for c in row.contact_cells))

    def _native_web_projection(self, key, row):
        if self._native_web_uses_measured_geometry():
            from game_monster_web_measured import measured_native_projection
            return measured_native_projection(self, key, row)
        return _projection(key, row)

    def _native_web_geometry(self) -> None:
        if self._native_web_uses_measured_geometry():
            from game_monster_web_measured import measured_native_geometry
            measured_native_geometry(self)
            return
        # No ordinary-grid ray may silently flatten the source gallery/flight.
        if any(height != 0 for _, _, height in self.grid.heights):
            raise ValueError('native_web_measured_geometry_requires_released_hook')
        if any(u.position.z != 0 or u.flight_altitude_feet != 0
               for u in self.units.values() if u.controller != 'scenery'):
            raise ValueError('native_web_measured_geometry_requires_released_hook')

    def _native_web_cells(self, target: Unit) -> list[WebContactCell]:
        self._native_web_geometry()
        if self._native_web_uses_measured_geometry():
            from game_monster_web_measured import measured_native_cells
            return measured_native_cells(self, target)
        cells = sorted(target.occupied_cells())
        if any(not self.grid.in_bounds(x, y) for x, y in cells):
            raise ValueError('native_web_full_footprint_out_of_bounds')
        return [WebContactCell(x=x, y=y, height_feet=0) for x, y in cells]

    def _native_web_clock(self, *, encounter_context: EncounterTurnContext | None = None) -> int:
        ctx = self._resolve_web_encounter_context(encounter_context=encounter_context)
        context = ctx.web_context
        return context.elapsed + max(0, ctx.round_number - context.arena_round)

    def _native_web_rows(self, *, encounter_context: EncounterTurnContext | None = None):
        context = self._native_web_context(encounter_context=encounter_context)
        return [(key, row) for key, row in context.state.monster_webs.items()
                if row.encounter == context.encounter]

    def _native_web_row(self, key: str, *, encounter_context: EncounterTurnContext | None = None) -> MonsterWebState:
        context = self._native_web_context(encounter_context=encounter_context)
        from game_botanical_scene_elapsed import native_timer_location
        row = context.state.monster_webs.get(key)
        encounter = next(e for e in context.program.encounters if e.id == context.encounter)
        actors = {c.actor for c in encounter.combatants
                  if getattr(c.creature, 'srd_ref', '') == GIANT_SPIDER.srd_ref
                  and context.program.owner.get(c.actor) == context.program.owner.get(encounter.id)}
        if (row is None or row.encounter != context.encounter
                or row.location != native_timer_location(self,context.state) or row.owner_actor not in actors
                or row.target_hero not in context.state.party.units):
            raise ValueError('native_web_actual_record_owner_required')
        return row

    def reconcile_monster_webs(self, *, encounter_context: EncounterTurnContext | None = None) -> None:
        """Rebuild disposable projections from already validated actual records.

        Load must validate the complete source/record pair before this adapter;
        this method is not permission to repair a damaged durable snapshot.
        """
        ctx = self._resolve_web_encounter_context(encounter_context=encounter_context)
        rows = dict(self._native_web_rows(encounter_context=ctx))
        target_ids = set()
        for key, row in rows.items():
            self._native_web_row(key, encounter_context=ctx)
            if row.target_hero not in self.units:
                if row.hp:
                    raise ValueError('native_elapsed_absent_native_web_contact_consumer_required')
                continue
            target = self.units[row.target_hero]
            target_ids.add(target.id)
            if row.hp and row.contact_cells != self._native_web_cells(target):
                raise ValueError('native_web_actual_contact_required')
            remove_status(target, spell='monster_web', source=key)
            if not row.hp:
                self.units.pop(key, None)
                continue
            existing = self.units.get(key)
            if existing is not None and not isinstance(existing, MonsterWebObject):
                raise ValueError('native_web_projection_identity_collision')
            self.units[key] = self._native_web_projection(key, row)
            if not is_web_walker(target) and 'restrained' not in target.condition_immunities:
                target.status_sources.append(dict(spell='monster_web', source=key,
                    side='ai', conditions=['restrained'], rounds=0, dc=GIANT_SPIDER.web.save_dc))
            sync_status(target)
        if ctx.botanical_context is not None:
            # Restrained/Speed, rules/SRD_CC_v5.2.pdf: changing Speed does not
            # erase distance already paid on this turn. Project only after all
            # live sources have been reconciled, retaining other restraints.
            for target_id in target_ids:
                self._project_measured_remaining(self.units[target_id])

    def registered_monster_webs(self) -> list[RegisteredWebSource]:
        return [RegisteredWebSource(id=key, kind='monster_object', owner=row.owner_actor,
            encounter=row.encounter, location=row.location,
            contact_cells=[c.model_copy(deep=True) for c in row.contact_cells])
            for key, row in self._native_web_rows() if row.hp > 0]

    def monster_web_awareness(self, walker: Unit) -> set[str]:
        """Same-ID contact only; this sensory fact never supplies Web sight."""
        if not is_web_walker(walker):
            return set()
        contact = {(c.x, c.y, c.height_feet) for c in self._native_web_cells(walker)}
        known = set()
        for web in self.registered_monster_webs():
            cells = {(c.x, c.y, c.height_feet) for c in web.contact_cells}
            if not contact & cells:
                continue
            for unit in self.units.values():
                if unit.id == walker.id or unit.controller not in {'player', 'ai'} or unit.dead:
                    continue
                if cells & {(c.x, c.y, c.height_feet) for c in self._native_web_cells(unit)}:
                    known.add(unit.id)
        return known

    def _native_web_target_legal(self, actor: Unit, target: Unit) -> bool:
        """Bounded botanical AI admission, not general printed Web targeting.

        This AI excludes downed and Restrained-immune heroes and selects the
        actual party. Printed Web can target a visible creature within60ft;
        these policy exclusions must not constrain a future general consumer.
        """
        from los import cover_between, has_los, occluder_cells
        from srd.hide import observer_can_see

        if self._native_web_uses_measured_geometry():
            from game_monster_web_measured import measured_native_target_legal
            return measured_native_target_legal(self, actor, target)
        self._native_web_geometry()
        context = self._native_web_context()
        encounter = next(e for e in context.program.encounters if e.id == context.encounter)
        if (self.units.get(actor.id) is not actor or block_for(actor) is not GIANT_SPIDER
                or actor.kind != 'giant_spider_natural'
                or actor.id not in {c.actor for c in encounter.combatants
                    if getattr(c.creature, 'srd_ref', None) == GIANT_SPIDER.srd_ref}
                or context.program.owner.get(actor.id) != context.program.owner.get(encounter.id)
                or context.state.actor_outcomes.get(actor.id) != 'alive'
                or context.state.mode != 'combat' or actor.dead or actor.hp <= 0
                or incapacitated(actor) or not monster_web_available(actor)
                or self.units.get(target.id) is not target
                or target.id not in context.state.party.units or target.controller != 'player'
                or target.dead or target.hp <= 0 or 'restrained' in target.condition_immunities):
            return False
        roster = list(self.units.values())
        solid = {(c.x, c.y) for c in encounter.geometry.blocked_cells}
        a, b = self._native_web_cells(actor), self._native_web_cells(target)
        distance = min(max(5*abs(x.x-y.x), 5*abs(x.y-y.y)) for x in a for y in b)
        return (distance <= GIANT_SPIDER.web.range_feet
            and observer_can_see(actor, target, roster)
            and cover_between(actor, target, roster) != 'total'
            and any(has_los((x.x,x.y), (y.x,y.y),
                solid | self.void_tiles | occluder_cells(roster, actor.id, target.id)) for x in a for y in b))

    def plan_monster_web_action(self, actor: Unit, heroes: list[Unit]) -> PendingCombat | None:
        """Original reviewed AI policy; planning consumes no use/Action/RNG."""
        if block_for(actor) is not GIANT_SPIDER:
            return None
        targets = [u for u in heroes if 'restrained' not in u.conditions
                   and self._native_web_target_legal(actor, u)]
        if not targets:
            return None
        target = min(targets, key=lambda u: (min(max(abs(x[0]-y[0]), abs(x[1]-y[1]))
            for x in actor.occupied_cells() for y in u.occupied_cells()), u.id))
        return PendingCombat(attacker_id=actor.id, defender_id=target.id, block_attack='monster_web')

    def _intercept_monster_web_block_event(self, pending):
        if pending.block_attack == 'monster_web':
            return True, self.resolve_monster_web(pending.attacker_id, pending.defender_id)
        return False, None

    def _next_native_web_id(self) -> str:
        context = self._native_web_context()
        prefix = 'web.bmb.' + context.encounter.removeprefix('encounter.bmb.').removeprefix('encounter.') + '.'
        numbers = []
        for key, _ in self._native_web_rows():
            suffix = key.removeprefix(prefix)
            if not key.startswith(prefix) or not suffix.isdecimal() or int(suffix) < 1 or str(int(suffix)) != suffix:
                raise ValueError('native_web_retained_sequence_invalid')
            numbers.append(int(suffix))
        key = prefix + str(max(numbers, default=0)+1)
        if key in context.state.monster_webs or key in self.units:
            raise ValueError('native_web_identity_collision')
        return key

    def resolve_monster_web(self, actor_id: str, target_id: str) -> PendingCombat | None:
        from combat import facing_toward, is_dodging

        actor, target = self.units.get(actor_id), self.units.get(target_id)
        if (actor is None or target is None or self.active_unit_id != actor.id
                or not actor.action_available or not self._native_web_target_legal(actor, target)):
            return None
        key = self._next_native_web_id()  # Validate retained identity before cost/RNG.
        self._consume_action(actor, magic=False)  # Native Action, never Extra Attack or Magic.
        actor.feature_uses[MONSTER_WEB_USE] = 0
        self._end_hide_if_any(actor, 'Web action')
        success = self._status_save(target, 'DEX', GIANT_SPIDER.web.save_dc,
            advantage=is_dodging(target), condition='restrained', source=actor)
        if not success:
            context = self._native_web_context()
            context.state.monster_webs[key] = MonsterWebState(owner_actor=actor.id,
                encounter=context.encounter, location=context.state.location,
                target_hero=target.id, contact_cells=self._native_web_cells(target),
                hp=GIANT_SPIDER.web.hit_points, created_round=self._native_web_clock(),
                destroyed_round=None)
            self.reconcile_monster_webs()
        origin, destination = (actor.position.x, actor.position.y), (target.position.x, target.position.y)
        actor.facing, target.facing = facing_toward(origin, destination), facing_toward(destination, origin)
        return PendingCombat(id=self._next_playback_id(), attacker_id=actor.id,
            defender_id=target.id, attacker_facing=actor.facing, defender_facing=target.facing,
            outcome='miss' if success else 'hit', resolved=True, delivery='buff',
            attack_name='Web', ability_id='monster_web', save_ability='DEX',
            save_dc=GIANT_SPIDER.web.save_dc, save_success=success)

    def _intercept_monster_web_hurt(self, unit, amount, dice, *, damage_type='', source=None, critical=False,
              components=None, maximum=None, spell=None, preserve_turn=False,
              encounter_context: EncounterTurnContext | None = None):
        del dice, critical, spell, preserve_turn
        if not isinstance(unit, MonsterWebObject):
            return None
        ctx = self._resolve_web_encounter_context(encounter_context=encounter_context)
        row = self._native_web_row(unit.id, encounter_context=ctx)
        if self._native_web_uses_measured_geometry():
            from game_monster_web_measured import validate_measured_native_projection
            validate_measured_native_projection(self, unit)
        expected = self._native_web_projection(unit.id, row)
        fields = ('kind', 'controller', 'creature_type', 'hp', 'hp_max', 'armor_class',
                  'damage_vulnerabilities', 'damage_immunities', 'position', 'footprint_w', 'footprint_h')
        if (self.units.get(unit.id) is not unit
                or any(getattr(unit, key) != getattr(expected, key) for key in fields)):
            raise ValueError('native_web_stale_damage_projection')
        if not row.hp:
            return 0
        values = components or [(amount, damage_type)]
        if any(type(value) is not int or value < 0 for value, _ in values):
            raise ValueError('native_web_actual_nonnegative_damage_required')
        if maximum is not None and (type(maximum) is not int or maximum < 0):
            raise ValueError('native_web_actual_nonnegative_damage_required')
        if any(value > 0 and kind == 'fire' for value, kind in values):
            # Actual fire impact may ignite a separate Web SPELL area. It never
            # creates a native burning zone or native next-turn damage timer.
            if ctx.botanical_context is not None:
                from adventure.botanical_flight_reach import physical_foot_height
                self._ignite_webs(unit.occupied_cells(), source,
                    height_feet=physical_foot_height(ctx.botanical_context.geometry, unit))
            else:
                self._ignite_webs(unit.occupied_cells(), source)
        taken = sum(damage_after_traits(unit, value, kind) for value, kind in values)
        if maximum is not None:
            taken = min(taken, maximum)
        hp = max(0, row.hp-taken)
        context = ctx.web_context
        context.state.monster_webs[unit.id] = MonsterWebState(**{
            **row.model_dump(), 'hp': hp,
            'destroyed_round': self._native_web_clock(encounter_context=ctx) if hp == 0 else None})
        unit.hp = hp
        if not hp:
            target = self.units[row.target_hero]
            remove_status(target, spell='monster_web', source=unit.id)
            if ctx.botanical_context is not None:
                self._project_measured_remaining(target)
            if not any(record.hp for record in context.state.monster_webs.values()):
                context.state.web_aftermath_positions = {}
        return taken

    def refresh_monster_web_contacts(self, *, encounter_context: EncounterTurnContext | None = None) -> None:
        """Call after real forced movement, within the same Work transaction."""
        ctx = self._resolve_web_encounter_context(encounter_context=encounter_context)
        context = ctx.web_context
        for key, row in self._native_web_rows(encounter_context=ctx):
            if row.hp:
                context.state.monster_webs[key] = MonsterWebState(**{
                    **row.model_dump(), 'contact_cells': [c.model_dump()
                        for c in self._native_web_cells(self.units[row.target_hero])]})
        if context.state.web_aftermath_positions:
            context.state.web_aftermath_positions = {key: self._native_web_cells(self.units[key])[0]
                for key in context.state.party.units}
        self.reconcile_monster_webs(encounter_context=ctx)

    def capture_monster_web_aftermath(self, *, encounter_context: EncounterTurnContext | None = None) -> None:
        """Capture real origins before existing durable_copy normalizes them."""
        ctx = self._resolve_web_encounter_context(encounter_context=encounter_context)
        context = ctx.web_context
        live = [row for _, row in self._native_web_rows(encounter_context=ctx) if row.hp]
        context.state.web_aftermath_positions = ({key: self._native_web_cells(self.units[key])[0]
            for key in context.state.party.units} if live else {})


def monster_web_bound(state: State, *, living_only: bool = False) -> bool:
    """Departure includes retained bodies; rests/advancement use living_only."""
    return any(row.hp > 0 and (not living_only or not state.party.units[row.target_hero].dead)
               for row in state.monster_webs.values())
