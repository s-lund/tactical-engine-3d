"""Actual measured Fly casting, source cleanup and fall settlement.

Fly p133, Concentration p179, Flying/Falling p182, Hover p183 and Speed p188,
rules/SRD_CC_v5.2.pdf; see NOTICE. The quartet's physical heights and solid
supports are authored geometry approved by the player, not SRD Size rules.
"""
from __future__ import annotations

from math import isfinite
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from adventure.botanical_flight import (FlightRoute, flight_legal_prefix, flight_reachable)
from adventure.botanical_runtime_bodies import runtime_body_facts, runtime_fall_plan
from game_botanical_flight_sources import FlyRegistration, checked_fly_source
from adventure.botanical_effect_volumes import runtime_flight_frame
from game_playback import PendingMove, PendingCombat
from models import AttackableUnit, FlightMoveView, ImpactSpec, Unit, Vec2
from srd.dice import Dice
from srd.feature_rules import incapacitated
from srd.mastery import effective_speed


class MeasuredMovement(BaseModel):
    """One actual turn's distance, shared by every ordinary movement mode."""
    model_config = ConfigDict(extra='forbid', validate_assignment=True,
                              allow_inf_nan=False)
    spent: float = Field(default=0, ge=0)
    dash_increase: float = Field(default=0, ge=0)
    projected_remaining: float | None = Field(default=None, ge=0)


class SettledFall(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    actor_id: str
    drop_feet: int = Field(ge=0)
    rolled_damage: int = Field(ge=0)
    taken_damage: int = Field(ge=0)
    overlapping_ids: tuple[str, ...]


@dataclass(frozen=True)
class PendingMeasuredFall:
    """Continuation owning one pre-landing measured fall across a Feather Fall decision."""
    actor_id: str
    plan: object
    support_loss: bool = False


@dataclass
class PendingFlightMove(PendingMove):
    flight_route: FlightRoute | None = None


class C5FlightMixin:
    def _measured_ledger(self, actor: Unit) -> MeasuredMovement:
        if not hasattr(self, '_measured_movement'):
            self._measured_movement = {}
        ledger = self._measured_movement.get(actor.id)
        if ledger is None:
            # This seam is entered before the first measured turn move. Normal
            # movement consumers seed/reset it at real turn boundaries, and
            # increment its distance rather than inferring losses of Speed.
            ledger = MeasuredMovement()
            self._measured_movement[actor.id] = ledger
        return ledger

    def _measured_turn_start(self, actor: Unit) -> None:
        if not hasattr(self, '_measured_movement'):
            self._measured_movement = {}
        self._measured_movement[actor.id] = MeasuredMovement()

    def _measured_allowances(self, actor: Unit) -> tuple[float, float]:
        ledger = self._measured_ledger(actor)
        source = checked_fly_source(self, actor)
        ground = max(0., effective_speed(actor) + ledger.dash_increase - ledger.spent)
        air = max(0., (source.effective_fly_speed_feet / 5 if source else 0)
                  + ledger.dash_increase - ledger.spent)
        return ground, air

    def _measured_dash_increase(self, actor: Unit) -> float:
        """Dash p180: use the speed selected by the current movement mode.

        Each Action/Bonus Action Dash retains its actual increase, shared by
        later mode switches. It cannot award a second increase on takeoff.
        """
        if actor.movement_mode == 'flight':
            source = checked_fly_source(self, actor)
            return source.effective_fly_speed_feet / 5 if source else 0.
        return effective_speed(actor)

    def _measured_view_speed(self, actor: Unit) -> float:
        """Current mode's backend Speed projection; preserve durable ground Speed."""
        return (self._measured_dash_increase(actor) if self.botanical_context is not None
                else effective_speed(actor) if {'wind_walk', 'wind_walk_descent'}.intersection(actor.conditions)
                else actor.movement_max)

    def _record_measured_dash(self, actor: Unit, increase: float) -> None:
        self._measured_ledger(actor).dash_increase += increase
        self._project_measured_remaining(actor)

    def _record_measured_distance(self, actor: Unit, cost: float) -> None:
        if type(cost) not in (int, float) or not isfinite(cost) or cost < 0:
            raise ValueError('Measured movement requires a finite legal cost.')
        self._measured_ledger(actor).spent += cost
        self._project_measured_remaining(actor)

    def _sync_measured_remaining(self, actor: Unit) -> None:
        """Retain an actual externally reduced allowance without gifting it back.

        Compare with the last projected allowance as well as current Speed:
        losing/restoring Speed itself must not masquerade as walked distance.
        Real ordinary legs synchronize before applying their own counted cost.
        """
        ledger = self._measured_ledger(actor)
        ground, air = self._measured_allowances(actor)
        expected = air if actor.movement_mode == 'flight' else ground
        ceiling = expected if ledger.projected_remaining is None else min(expected, ledger.projected_remaining)
        ledger.spent += max(0., ceiling - actor.movement_remaining)
        self._project_measured_remaining(actor)

    def _project_measured_remaining(self, actor: Unit) -> None:
        from game_action_dispatch import MEASURED_REMAINING_GUARD_HOOKS

        for hook_name in MEASURED_REMAINING_GUARD_HOOKS:
            guard = getattr(self, hook_name, None)
            if guard is not None and guard(actor):
                return
        if getattr(self,'_botanical_scene_owner',None) is not None:
            from game_botanical_support_egress import suppress_quiet_egress_turn_projection
            if suppress_quiet_egress_turn_projection(self,actor):
                return
        ground, air = self._measured_allowances(actor)
        actor.movement_remaining = air if actor.movement_mode == 'flight' else ground
        self._measured_ledger(actor).projected_remaining = actor.movement_remaining

    def _fly_targets(self, caster: Unit, ability) -> list[Unit]:
        if self.botanical_context is None:
            return []
        _, body, others = runtime_body_facts(self, caster, require_hero=True)
        bodies = {b.id: b for b in (body, *others)}
        result = []
        for target in self.units.values():
            # The player's explicit selection supplies willingness for their
            # own living hero, including an unconscious recipient. Conditions
            # restrict the creature's own movement, not another caster's grant.
            # Dead creatures, hostile creatures and unbound NPCs are excluded.
            if target.controller != caster.controller or target.dead:
                continue
            a, b = body, bodies[target.id]
            distance = min(max(abs(x - tx) * 5, abs(y - ty) * 5,
                               abs(a.foot_feet - b.foot_feet))
                           for x in range(a.x, a.x + a.width)
                           for y in range(a.y, a.y + a.height)
                           for tx in range(b.x, b.x + b.width)
                           for ty in range(b.y, b.y + b.height))
            if distance <= ability.range_feet:
                from adventure.botanical_sight import clear_path
                if clear_path(self.botanical_context, caster, target, self.units.values()):
                    result.append(target)
        return sorted(result, key=lambda u: u.id)

    def _adjust_c5_flight_ability_enablement(self, actor, ability, units, result):
        if ability.id != 'fly' or not result[0]:
            return result
        if self.botanical_context is None:
            return False, 'Fly requires an arena with measured clearance.', result[2]
        if not self._fly_targets(actor, ability):
            return False, 'No willing hero is within range.', result[2]
        return result

    def _cast_fly(self, caster, ability, action):
        enabled, reason, _ = self._ability_enablement(caster, ability,
                                                     self.units.values())
        if not enabled:
            raise ValueError(reason)
        legal = {u.id: u for u in self._fly_targets(caster, ability)}
        if action.confirm:
            ids = list(action.target_ids or self.selected_target_ids)
            if not ids or len(ids) != len(set(ids)) or len(ids) > ability.max_targets:
                raise ValueError('Choose each willing hero once, within the target limit.')
            if any(key not in legal for key in ids):
                raise ValueError('That hero can no longer receive Fly.')
            return self._resolve_fly(caster, ability, [legal[key] for key in ids])
        if action.target_id:
            if action.target_id not in legal:
                raise ValueError('Choose a living hero within reach.')
            if self.armed_action_id != 'fly':
                self.armed_action_id, self.selected_target_ids = 'fly', []
            key = action.target_id
            if key in self.selected_target_ids:
                self.selected_target_ids.remove(key)
            else:
                if len(self.selected_target_ids) >= ability.max_targets:
                    raise ValueError('Fly has reached its target limit.')
                self.selected_target_ids.append(key)
        else:
            self.armed_action_id, self.selected_target_ids = 'fly', []
        return self.to_state()

    def _resolve_fly(self, caster, ability, targets):
        legal = {u.id for u in self._fly_targets(caster, ability)}
        if (not targets or len({u.id for u in targets}) != len(targets)
                or len(targets) > ability.max_targets
                or any(self.units.get(u.id) is not u or u.id not in legal for u in targets)):
            raise ValueError('Choose living heroes within reach.')
        enabled, reason, _ = self._ability_enablement(caster, ability, self.units.values())
        if not enabled:
            raise ValueError(reason)
        rows = [FlyRegistration(spell='fly', source=caster.id, side=caster.controller,
            conditions=[], concentration=True, slot=ability.slot_level,
            rounds=ability.duration_rounds, dc=0,
            metamagic={'option': ability.metamagic} if ability.metamagic else {}).model_dump()
            for _ in targets]
        # An atomic replacement installs the new source before deciding which
        # previously airborne recipients have truly lost their final provider.
        self._fly_cast_depth = getattr(self, '_fly_cast_depth', 0) + 1
        try:
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, targets)
            for target, row in zip(targets, rows):
                target.status_sources.append(row)
        finally:
            self._fly_cast_depth -= 1
        self._settle_lost_flight()
        self._disarm()
        self._push_log('buff', actor=caster.name,
            text=f'{caster.name} casts Fly on {", ".join(u.name for u in targets)}.')
        point = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(caster, targets[0], ability=ability,
            outcome='hit', target_ids=[u.id for u in targets],
            impact=ImpactSpec(style='buff', asset='fly', origin=point,
                target=Vec2(x=targets[0].position.x, y=targets[0].position.y),
                tiles=[Vec2(x=u.position.x, y=u.position.y) for u in targets]))
        return self.to_state()

    def _fly_targeting(self, caster, ability):
        targets = self._fly_targets(caster, ability)
        return ([Vec2(x=x, y=y) for u in targets for x, y in u.occupied_cells()],
                [AttackableUnit(unit_id=u.id, hit_chance=0, attack_bonus=0,
                    target_ac=u.armor_class, attack_name='Fly',
                    selected=u.id in self.selected_target_ids) for u in targets], [])

    def _flight_routes(self, actor, *, movement_kind='ordinary', allowance=None):
        from game_action_dispatch import FLIGHT_ROUTES_HOOKS, dispatch_first_handled

        handled = dispatch_first_handled(
            self,
            FLIGHT_ROUTES_HOOKS,
            actor,
            movement_kind=movement_kind,
            allowance=allowance,
        )
        if handled is not None:
            return handled
        if self.botanical_context is None or checked_fly_source(self, actor) is None:
            return {}
        frame = runtime_flight_frame(self, actor, movement_kind=movement_kind)
        self._sync_measured_remaining(actor)
        ground, air = self._measured_allowances(actor)
        if allowance is not None:
            ground = air = allowance
        return flight_reachable(frame, air, ground_allowance_squares=ground)

    def _flight_feature_move_paths(self, actor, feature, proceed):
        if (self.botanical_context is not None and checked_fly_source(self, actor)
                and not (actor.movement_mode == 'ground' and 'prone' in actor.conditions)):
            allowance = self._feature_distance(actor, feature)
            return {point: route for point, route in self._flight_routes(
                actor, movement_kind='feature', allowance=allowance).items()
                if len(route.path) > 1}
        if self.botanical_context is not None and actor.movement_mode != 'ground':
            return {}  # Airborne unit mid-fall (awaiting Feather Fall) has no ground feature paths.
        return proceed()

    def _flight_offer_feature_move(self, actor, feature, *, paths=None, proceed):
        from game_c5_actions import FeatureMoveAward
        from models import DecisionOption
        paths = self._feature_move_paths(actor, feature) if paths is None else paths
        if not paths or not isinstance(next(iter(paths.values())), FlightRoute):
            return proceed(paths)
        label = {'champion_move': 'Remarkable Athlete', 'tactical_shift': 'Tactical Shift',
                 'cunning_strike_withdraw': 'Cunning Strike: Withdraw'}[feature]
        award = FeatureMoveAward(actor_id=actor.id, feature=feature,
            origin=(actor.position.x, actor.position.y),
            allowance=self._feature_distance(actor, feature))
        return self._offer_decision(actor, label,
            'Move up to half your Speed without spending movement or provoking Opportunity Attacks.',
            kind='feature_move', options=[DecisionOption(
                id=f'{point.x},{point.y},{point.height_feet}',
                label=f'Move to ({point.x}, {point.y}) at {point.height_feet} feet',
                target=Vec2(x=point.x, y=point.y)) for point in paths],
            data={'paths': {f'{p.x},{p.y},{p.height_feet}': route
                           for p, route in paths.items()}, 'award': award,
                  'flight_origin': next(iter(paths.values())).path[0]})

    def _flight_use_feature_move(self, actor, option, data, action, proceed):
        if 'flight_origin' not in data:
            return proceed()
        award, route = data['award'], data['paths'].get(option.id)
        if (action.allocations or award.actor_id != actor.id or route is None
                or route.path[0] != data['flight_origin']):
            raise ValueError('That optional movement is no longer available.')
        pending = PendingFlightMove(id=self._next_playback_id(), unit_id=actor.id,
            path=[(p.x, p.y) for p in route.path],
            facings=[e.facing or actor.facing for e in route.edges],
            flight_route=route, free=True, movement_kind='feature', award=award)
        if (not self._validate_queued_flight(pending, actor)
                or pending.flight_route.path != route.path):
            raise ValueError('That optional movement is no longer available.')
        self.pending_decision, self._decision_data = None, {}
        for event in self._flight_events(actor, pending.flight_route, award=award):
            self._enqueue(event)
        return self.to_state()

    def _flight_move_views(self, selected):
        quiet_views = getattr(self, '_quiet_flight_move_views', None)
        if quiet_views is not None:
            overridden = quiet_views(selected)
            if overridden is not None:
                return overridden
        if (selected is None or self.deployment_pending or self._pending is not None
                or self.pending_decision is not None or selected.controller != 'player'
                or not self._is_own_turn(selected)):
            return []
        return [FlightMoveView(x=p.x, y=p.y, height_feet=p.height_feet,
                movement_mode=p.mode, cost=float(route.cost))
                for p, route in self._flight_routes(selected).items() if len(route.path) > 1]

    def _measured_view_heights(self, viewed):
        support_heights = getattr(self, '_support_measured_view_heights', None)
        if support_heights is not None:
            overridden = support_heights(viewed)
            if overridden is not None:
                return overridden
        if self.botanical_context is None:
            return {}
        from adventure.botanical_flight_reach import physical_foot_height
        return {u.id: physical_foot_height(self.botanical_context.geometry, u) for u in viewed}

    def _measured_ground_playback_heights(self, pending, actor):
        def _core():
            if self.botanical_context is None or actor is None:
                return None
            from adventure.botanical_geometry import stand_height
            return [stand_height(self.botanical_context.geometry, actor,
                Vec2(x=x, y=y)) for x, y in pending.path]

        wrap = getattr(self, '_wrap_support_measured_ground_playback_heights', None)
        if wrap is not None:
            return wrap(pending, actor, _core)
        return _core()

    def _measured_view_supports(self):
        if self.botanical_context is None:
            values = {}
        else:
            values = {f'{p.x},{p.y}': p.height_feet for p in self.botanical_context.geometry.surfaces
                if self.visible_cells is None or (p.x, p.y) in self.discovered_cells}
        augment = getattr(self, '_augment_support_measured_view_supports', None)
        if augment is not None:
            return augment(values)
        return values

    def _move_flight(self, unit_id, target):
        self._require_player_turn()
        self._require_no_pending()
        actor = self.units.get(unit_id)
        if actor is None or actor.controller != 'player' or self.selected_unit_id != unit_id:
            raise ValueError('Select your active hero before moving.')
        route = next((route for point, route in self._flight_routes(actor).items()
            if (point.x, point.y, point.height_feet) == (target.x, target.y, target.height_feet)), None)
        if route is None or len(route.path) < 2:
            raise ValueError('That measured destination is not reachable.')
        self._reachable = {}
        for event in self._flight_events(actor, route):
            self._enqueue(event)
        return self.to_state()

    @staticmethod
    def _flight_probe(actor, point):
        return actor.model_copy(update={'position': actor.position.model_copy(
            update={'x': point.x, 'y': point.y}), 'movement_mode': point.mode,
            'flight_altitude_feet': point.height_feet if point.mode == 'flight' else 0})

    @staticmethod
    def _flight_slice(route, start, end):
        edges = route.edges[start:end]
        return FlightRoute(route.actor_id, route.context, route.movement_kind,
            sum(e.cost for e in edges), route.path[start:end + 1], edges)

    def _flight_discovery_route(self, actor, route):
        support_discovery = getattr(self, '_support_flight_discovery_route', None)
        if support_discovery is not None:
            overridden = support_discovery(actor, route)
            if overridden is not None:
                return overridden
        if actor.controller != 'player' or not self.initiative_order:
            return route
        _, known = self._visibility()
        if all(unit.id in known for unit in self.units.values()
               if unit.controller == 'ai' and not unit.dead):
            return route
        original = actor.position, actor.movement_mode, actor.flight_altitude_feet
        try:
            for index, point in enumerate(route.path[1:], 1):
                actor.position = actor.position.model_copy(update={'x': point.x, 'y': point.y})
                actor.movement_mode = point.mode
                actor.flight_altitude_feet = point.height_feet if point.mode == 'flight' else 0
                _, seen = self._visibility()
                if any(key not in known and self.units[key].controller == 'ai'
                       and not self.units[key].dead for key in seen):
                    self._push_log('check', actor=actor.name,
                        text=f'{actor.name} stops after spotting an enemy.')
                    return self._flight_slice(route, 0, index)
        finally:
            actor.position, actor.movement_mode, actor.flight_altitude_feet = original
        return route

    def _flight_events(self, actor, route, *, award=None):
        """Ordinary self-propelled flight provokes before leaving real reach.

        Each contact beat settles before a retained tail is revalidated. Feature
        awards use their own distance, never ordinary movement or Reactions.
        """
        from game_action_dispatch import FLIGHT_EVENTS_HOOKS, dispatch_first_handled

        handled = dispatch_first_handled(
            self, FLIGHT_EVENTS_HOOKS, actor, route, award=award
        )
        if handled is not None:
            return handled
        from adventure.botanical_flight_reach import footprint_distance_feet
        from adventure.botanical_sight import flight_departure_can_see
        from srd.opportunity import can_make_opportunity
        from srd.status import charmed_by
        route = self._flight_discovery_route(actor, route)
        events, last = [], 0
        roster = list(self.units.values())

        def segment(end):
            nonlocal last
            if end <= last:
                return
            part = self._flight_slice(route, last, end)
            events.append(PendingFlightMove(unit_id=actor.id,
                path=[(p.x, p.y) for p in part.path],
                facings=[e.facing or actor.facing for e in part.edges],
                flight_route=part, movement_kind=route.movement_kind,
                free=award is not None, award=award, cancellable=award is None))
            last = end

        for index, edge in enumerate(route.edges):
            before, after = self._flight_probe(actor, edge.start), self._flight_probe(actor, edge.end)
            if award is None and 'disengage' not in actor.conditions:
                observers = [u for u in roster if u.controller != actor.controller
                    and u.id != actor.id and can_make_opportunity(u) and not charmed_by(u, actor)
                    and footprint_distance_feet(self.botanical_context.geometry, u, before)
                        <= u.range_feet < footprint_distance_feet(self.botanical_context.geometry, u, after)
                    and flight_departure_can_see(self, u, actor, edge.start, roster)]
                if observers:
                    segment(index)
                    events.extend(PendingCombat(attacker_id=u.id, defender_id=actor.id,
                        opportunity=True) for u in sorted(observers, key=lambda u: u.id))
            if any(not self._web_contact(before, area) and self._web_contact(after, area)
                   for _, area in self._web_areas()):
                segment(index + 1)
        segment(len(route.edges))
        return events

    def _validate_queued_flight(self, pending, actor):
        from game_action_dispatch import FLIGHT_QUEUE_VALIDATOR_HOOKS, dispatch_queue_validator

        def _core_validate() -> bool:
            if pending.flight_route is None or checked_fly_source(self, actor) is None:
                return False
            frame = runtime_flight_frame(self, actor, movement_kind=pending.movement_kind)
            ground, air = self._measured_allowances(actor)
            if pending.award is not None:
                award = pending.award
                if award.actor_id != actor.id:
                    return False
                ground = air = max(0., min(award.allowance,
                    self._feature_distance(actor, award.feature)) - award.spent)
            checked = flight_legal_prefix(frame, pending.flight_route, air,
                                          ground_allowance_squares=ground)
            if checked.route is None:
                return False
            pending.flight_route = checked.route
            pending.path = [(p.x, p.y) for p in checked.route.path]
            pending.facings = [edge.facing or actor.facing for edge in checked.route.edges]
            return True

        return dispatch_queue_validator(
            self, FLIGHT_QUEUE_VALIDATOR_HOOKS, pending, actor, _core_validate
        )

    def _settle_flight_move(self, pending, actor):
        support_settle = getattr(self, '_support_settle_flight_move', None)
        if support_settle is not None:
            state = support_settle(pending, actor)
            if state is not None:
                return state
        if not self._validate_queued_flight(pending, actor):
            return self._advance_queue()
        route = pending.flight_route
        for edge in route.edges:
            previous_cells = set(actor.occupied_cells())
            point = edge.end
            actor.position.x, actor.position.y = point.x, point.y
            actor.movement_mode = point.mode
            actor.flight_altitude_feet = point.height_feet if point.mode == 'flight' else 0
            if edge.facing:
                actor.facing = edge.facing
            actor.moved_this_turn = True
            if pending.award is None:
                self._record_measured_distance(actor, edge.cost)
            else:
                pending.award.spent += edge.cost
            self._web_enter(actor, previous_cells, previous_height_feet=edge.start.height_feet)
        self._project_measured_remaining(actor)
        return self._advance_queue()

    def _cancel_flight(self, stop):
        """Stop on an exact retained physical waypoint, never its XY alias."""
        support_cancel = getattr(self, '_support_cancel_flight', None)
        if support_cancel is not None:
            state = support_cancel(stop)
            if state is not None:
                return state
        from copy import deepcopy
        pending = self._pending
        if not isinstance(pending, PendingFlightMove) or not pending.cancellable:
            raise ValueError('No cancellable measured move is playing.')
        actor = self.units.get(pending.unit_id)
        if actor is None or pending.flight_route is None:
            raise ValueError('That measured move is no longer available.')
        checked = deepcopy(pending)
        if not self._validate_queued_flight(checked, actor):
            raise ValueError('That measured move is no longer available.')
        index = next((i for i, p in enumerate(checked.flight_route.path)
            if (p.x, p.y, p.height_feet) == (stop.x, stop.y, stop.height_feet)), None)
        if index is None:
            raise ValueError('Choose a physical waypoint on the retained path.')
        if index:
            checked.flight_route = self._flight_slice(checked.flight_route, 0, index)
            # Traversable occupied volume is not necessarily a legal stopping
            # point. Revalidate that exact stop before any state/cost mutation.
            if (not self._validate_queued_flight(checked, actor)
                    or checked.flight_route.path[-1].height_feet != stop.height_feet
                    or (checked.flight_route.path[-1].x, checked.flight_route.path[-1].y) != (stop.x, stop.y)):
                raise ValueError('That physical waypoint is not a legal stop.')
        self._pending, self._playback_queue = None, []
        if not index:
            return self._finish_player_after_action(actor)
        return self._settle_flight_move(checked, actor)

    def _is_quiet_botanical_mode(self) -> bool:
        owner = getattr(self, '_botanical_scene_owner', None)
        return owner is not None and owner.work.state.mode != 'combat'

    def _measured_feather_fall_paused_ids(self) -> set[str]:
        paused: set[str] = set()
        if self.pending_decision is not None and self._decision_data.get('kind') == 'feather_fall':
            paused.update((self._decision_data.get('measured_falls') or {}).keys())
        for _, payload in getattr(self, '_decision_queue', ()):
            if payload.get('kind') == 'feather_fall':
                paused.update((payload.get('measured_falls') or {}).keys())
        return paused

    def _measured_fall_mode(self) -> tuple[bool, bool]:
        return getattr(self, '_measured_fall_settlement_mode', (False, False))

    def _run_fall_plan(self, actor, plan, *, feather_fall_protected: bool = False, skip_feather_fall: bool = False):
        prev = getattr(self, '_measured_fall_settlement_mode', (False, False))
        self._measured_fall_settlement_mode = (feather_fall_protected, skip_feather_fall)
        try:
            return self._settle_fall_plan(actor, plan)
        finally:
            self._measured_fall_settlement_mode = prev

    def _settle_or_offer_measured_falls(self, entries, *, support_loss: bool = False) -> tuple[SettledFall, ...]:
        if not entries:
            return ()
        if (
            not self._is_quiet_botanical_mode()
            and callable(getattr(self, '_offer_measured_feather_fall', None))
        ):
            out = self._offer_measured_feather_fall(entries, support_loss=support_loss)
            if out is None:
                return ()
            return out
        settled = []
        for actor, plan in entries:
            result = self._run_fall_plan(actor, plan, skip_feather_fall=True)
            if result is not None:
                settled.append(result)
        return tuple(settled)

    def _settle_lost_flight(self) -> tuple[SettledFall, ...]:
        if getattr(self, '_fly_cast_depth', 0):
            return ()
        paused = self._measured_feather_fall_paused_ids()
        immediate = []
        reactable = []
        for actor_id in tuple(self.units):
            actor = self.units.get(actor_id)
            if actor is None or actor_id in paused:
                continue  # Native reconciliation or pending Feather Fall continuation owns this unit.
            from game_monster_web import MonsterWebObject
            if isinstance(actor, MonsterWebObject) and actor.movement_mode == 'flight':
                from game_monster_web_measured import validate_measured_native_projection
                validate_measured_native_projection(self, actor)
                continue  # Physical native object projection has no creature Fly lifecycle.
            if actor.movement_mode != 'flight' or checked_fly_source(self, actor):
                continue
            plan = runtime_fall_plan(self, actor)
            if plan.drop_feet >= 10 and not actor.dead and not self._is_quiet_botanical_mode():
                reactable.append((actor, plan))
            else:
                immediate.append((actor, plan))
        settled = []
        for actor, plan in immediate:
            result = self._run_fall_plan(actor, plan, skip_feather_fall=True)
            if result is not None:
                settled.append(result)
        if reactable:
            settled.extend(self._settle_or_offer_measured_falls(reactable, support_loss=False))
        return tuple(settled)

    def _settle_fall_plan(self, actor, plan):
        def _core():
            feather_fall_protected, skip_feather_fall = self._measured_fall_mode()
            # Spell Descriptions → Feather Fall p. 130, rules/SRD_CC_v5.2.pdf:
            # pause BEFORE mutating airborne/support state so the measured
            # continuation owns pre-landing position, support, Web contact and the
            # final ForcedFallEvent receipt across Use or Skip.
            if (
                not feather_fall_protected
                and not skip_feather_fall
                and plan.drop_feet >= 10
                and not actor.dead
                and not self._is_quiet_botanical_mode()
                and callable(getattr(self, '_feather_fall_eligible_reactors', None))
                and self._feather_fall_eligible_reactors([actor.id])
            ):
                self._offer_measured_feather_fall(
                    [(actor, plan)],
                    support_loss=(plan.start.mode == 'ground'),
                )
                return None
            from game_authored_object_measured import uses_measured_objects
            from contextlib import nullcontext
            from game_botanical_object_support import _actual_fall_support_scope, commit_actual_landing_support
            measured = uses_measured_objects(self)
            scope = _actual_fall_support_scope(self, actor, plan) if measured else nullcontext()
            with scope:
                actor.movement_mode, actor.flight_altitude_feet = 'ground', 0
                actor.hover_z = 0
                if measured:
                    commit_actual_landing_support(self, actor, plan)
                if getattr(self, '_monster_web_context', None) is not None:
                    self.refresh_monster_web_contacts()
                if feather_fall_protected:
                    rolled = 0
                    taken = 0
                else:
                    dice = Dice(self.rng)
                    rolled = dice.roll(min(20, plan.drop_feet // 10), 6) if not actor.dead else 0
                    if rolled and hasattr(self, '_monk_slow_fall_reduce'):
                        rolled = self._monk_slow_fall_reduce(actor, rolled)
                    taken = self._hurt(actor, rolled, dice, damage_type='bludgeoning') if rolled else 0
                    if taken and 'prone' not in actor.conditions and not actor.dead:
                        actor.conditions.append('prone')
                self._web_enter(actor, set(actor.occupied_cells()), previous_height_feet=plan.start.height_feet)
                if getattr(self, '_monster_web_context', None) is not None:
                    self.refresh_monster_web_contacts()
                self._project_measured_remaining(actor)
                if not feather_fall_protected:
                    self._push_log('check', actor=actor.name, text=f'{actor.name} falls {plan.drop_feet} feet and takes {taken} damage.')
                return SettledFall(actor_id=actor.id, drop_feet=plan.drop_feet, rolled_damage=rolled,
                    taken_damage=taken, overlapping_ids=plan.landing_overlap_ids)

        wrap = getattr(self, '_wrap_scene_runtime_settle_fall_plan', None)
        if wrap is not None:
            return wrap(actor, plan, _core)
        return _core()

    def _settle_object_support_loss(self, object_id):
        def _core():
            from game_botanical_object_support import support_loss_plan
            registry = getattr(self, '_botanical_object_supports', {})
            actors = [record.unit for record in tuple(registry.values()) if record.support.object_id == object_id]
            plans = tuple((actor, support_loss_plan(self, actor)) for actor in actors)
            immediate = []
            reactable = []
            for actor, plan in plans:
                if plan.drop_feet >= 10 and not actor.dead and not self._is_quiet_botanical_mode():
                    reactable.append((actor, plan))
                else:
                    immediate.append((actor, plan))
            settled = []
            for actor, plan in immediate:
                result = self._run_fall_plan(actor, plan, skip_feather_fall=True)
                if result is not None:
                    settled.append(result)
            if reactable:
                settled.extend(self._settle_or_offer_measured_falls(reactable, support_loss=True))
            return tuple(settled)

        wrap = getattr(self, '_wrap_support_settle_object_support_loss', None)
        if wrap is not None:
            return wrap(object_id, _core)
        return _core()

    def _measured_shared_space_end(self, actor: Unit) -> None:
        if self.botanical_context is None or actor.size == 'tiny':
            return
        _,body,others = runtime_body_facts(self, actor)
        sizes = ('tiny', 'small', 'medium', 'large', 'huge', 'gargantuan')
        cells = set(actor.occupied_cells())
        for other in others:
            overlap = (cells & {(other.x + dx, other.y + dy)
                for dx in range(other.width) for dy in range(other.height)}
                and max(body.foot_feet, other.foot_feet)
                    < min(body.foot_feet + body.body_feet, other.foot_feet + other.body_feet))
            if overlap and sizes.index(actor.size) <= sizes.index(other.size):
                if 'prone' not in actor.conditions:
                    actor.conditions.append('prone')
                return
