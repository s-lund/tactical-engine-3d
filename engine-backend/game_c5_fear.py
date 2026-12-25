"""Fear consumers prepared for explicit GameSession integration; see NOTICE.

Fear p130, Frightened p182, Dash p180, Concentration p178 and Combining Spell
Effects: rules/SRD_CC_v5.2.pdf. This module does not register spells, install
shared hooks, grant access or own the visualizer. The coordinator owns those
integration steps. Held equipment retains its original inventory owner.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import heapq
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

from game_botanical_scene_elapsed import source_unit
from models import CastAction, CharacterRecord, DroppedHeldItem, ImpactSpec, Unit, Vec2
from pathfinding import PathResult
from srd.abilities import AbilityDef, unit_spell_save_dc
from srd.c5_draconic_spells import fear_requires_dash, fear_retry_due
from srd.feature_rules import incapacitated
from srd.status import charmed_by, protected_condition, remove_status, sync_status


FEAR_ABILITY = AbilityDef(
    id='fear', label='Fear', kind='spell', cost='action', slot_level=3,
    concentration=True, duration_rounds=10, range_feet=30, touch=False,
    max_targets=0, target_filter='area', multi_confirm=False, icon='fear',
    delivery='buff', save_ability='WIS', requires_seen=False,
    description='30-ft Cone. Wisdom save or drop held items and become '
    'Frightened. Dash away by the safest route each turn. Repeat the save '
    'at turn end if the caster is out of line of sight. Concentration, 1 minute.')


class FearSource(BaseModel):
    """Closed existing status-source payload, with one caster-owned clock."""
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
    spell: Literal['fear'] = 'fear'
    source: str = Field(min_length=1)
    side: Literal['player', 'ai']
    conditions: list[Literal['frightened']] = Field(min_length=1, max_length=1)
    rounds: int = Field(ge=1, le=20)
    dc: int = Field(ge=1)
    metamagic: dict[str, JsonValue] = Field(default_factory=dict)
    concentration: Literal[True] = True
    slot: int = Field(ge=3, le=9)

    @field_validator('concentration', mode='before')
    @classmethod
    def checked_concentration(cls, value):
        if type(value) is not bool or not value:
            raise ValueError('Fear requires its actual Concentration source.')
        return value


@dataclass(frozen=True)
class HeldDropPlan:
    """An actual record and represented active slots; never inventory stock."""
    record: CharacterRecord | None
    slots: tuple[tuple[str, str, str], ...]  # preset slot, item id, obligation slot


@dataclass
class FearTurnContinuation:
    """Server-only continuation; neither a portable resource nor a timer."""
    actor_id: str
    source_id: str
    boundary: tuple[int, int, str, str]
    done: bool = False


def held_drop_plan(game, unit: Unit) -> HeldDropPlan:
    """Check actual personally owned active holding before rolling or spending.

    Carried focus/loose props and monster anatomical attacks are not invented
    holdings. Managed gear without its real record refuses instead of cloning
    stock. Stash, inactive presets and merely carried objects do not drop.
    """
    stock = game.consumable_stock
    record = stock.characters.get(unit.id) if stock is not None else None
    if record is None:
        if unit.equipment_managed or unit.equipped_weapon_id or unit.offhand_profile or unit.carried_light:
            raise ValueError('Held equipment requires its actual personal record.')
        return HeldDropPlan(None, ())
    import gear
    checked = record.model_copy(deep=True)
    gear.validate(checked)
    active = checked.equipped.weapon_sets[checked.equipped.active_set]
    owned = Counter()
    for item in checked.carried:
        owned[item.id] += item.qty
    unavailable = Counter(item.item_id for item in unit.dropped_held_items)
    holding = Counter(item for item in (active.main_hand, active.off_hand) if item)
    if any(qty > owned[item] - unavailable[item] for item, qty in holding.items()):
        raise ValueError('That held item is already dropped or is not personally owned.')
    slots = []
    for name, item in (('main_hand', active.main_hand), ('off_hand', active.off_hand)):
        if item is None:
            continue
        obligation = 'shield' if item == 'shield' else 'light' if (
            item in {'torch', 'lamp', 'hooded_lantern'} and checked.light_state.get('lit') == item
        ) else name
        slots.append((name, item, obligation))
    return HeldDropPlan(record, tuple(slots))


def drop_held_items(game, unit: Unit, plan: HeldDropPlan | None = None) -> list[DroppedHeldItem]:
    """Deactivate the actual active equipment; retain its owned quantity once.

    The record is arena-local, so the coordinator must reconcile it at every
    campaign combat boundary. Pickup/don and light-floor presentation are
    separately owned integrations; expiry/rest never retrieve an obligation.
    """
    import gear
    from srd.carried_light import projection
    plan = held_drop_plan(game, unit) if plan is None else plan
    current = held_drop_plan(game, unit)
    if current.record is not plan.record or current.slots != plan.slots:
        raise ValueError('Held equipment changed before Fear resolved.')
    if not plan.slots:
        return []
    record = plan.record
    previous = record.model_copy(deep=True)
    active = record.equipped.weapon_sets[record.equipped.active_set]
    dropped = []
    for slot, item, obligation in plan.slots:
        setattr(active, slot, None)
        dropped.append(DroppedHeldItem(item_id=item, held_slot=obligation,
            position=Vec2(x=unit.position.x, y=unit.position.y)))
    gear.validate(record)
    gear.apply_stats(record, unit, previous)
    unit.carried_light = projection(record)
    unit.dropped_held_items.extend(dropped)
    # Compatibility with the actual Attack/retrieve-weapon consumer. Typed
    # obligations remain the authority; no automatic clearing on Fear removal.
    from srd.equipment import WEAPONS
    if any(item.item_id in WEAPONS for item in dropped):
        unit.dropped_weapon = True
        unit.dropped_weapon_at = Vec2(x=unit.position.x, y=unit.position.y)
    return dropped


def reconcile_held_records(game, records: dict[str, CharacterRecord]) -> None:
    """Copy changed equipment only; preserve campaign-owned fuel and supplies.

    Current campaign clocks own light fuel. Dropping changes active holding,
    not remaining fuel, stock, inactive presets or stash. Called before normal
    refresh_equipment and aftermath so old authoritative gear cannot reappear.
    """
    if game.consumable_stock is None:
        return
    for uid, record in records.items():
        actor = game.units.get(uid)
        arena_record = game.consumable_stock.characters.get(uid)
        if actor is not None and actor.dropped_held_items and arena_record is not None:
            record.equipped = arena_record.equipped.model_copy(deep=True)


def active_fear_sources(game, unit: Unit) -> list[FearSource]:
    """Live rows only; Fear uses the latest equally potent spell instance."""
    if unit.dead or 'frightened' in unit.condition_immunities:
        return []
    live = []
    for raw in unit.status_sources:
        if raw.get('spell') != 'fear':
            continue
        row = FearSource.model_validate(raw)
        from game_botanical_scene_elapsed import source_unit
        caster = source_unit(game, row.source)
        if (caster is None or caster.dead or incapacitated(caster)
                or caster.concentrating_ability != 'fear'
                or caster.concentration_rounds_left <= 0
                or unit.id not in caster.concentration_target_ids
                or protected_condition(unit, caster, 'frightened')):
            continue
        if caster.concentration_rounds_left > row.rounds:
            raise ValueError('Fear source clock exceeds its registered duration.')
        live.append(row)
    if not live:
        return []
    # Fear has no stronger higher-rank effect. Combining Spell Effects p106:
    # equally potent instances use the latest, independently of paid rank.
    return [live[-1]]


def fear_source_visible(game, observer: Unit, source: Unit) -> bool:
    """Existing LOS predicate, distinct from hidden detection/target knowledge.

    Fear p130 asks line of sight. The accepted shared LOS lock is retained;
    observer_can_see is intentionally not used to turn a hidden caster into a
    wall. Height-aware LOS is a separately owned coordinator integration.
    """
    from game_botanical_scene_elapsed import foreign_source_visible
    foreign = foreign_source_visible(game, observer, source)
    if foreign is not None:
        return foreign
    from srd.hide import would_have_los
    return would_have_los(observer, source, game.units.values())


def frightened_sources(game, unit: Unit) -> list[Unit]:
    """Source references for shared Frightened movement/check/attack hooks."""
    from game_botanical_scene_elapsed import source_unit
    rows = [source_unit(game,row.source) for row in active_fear_sources(game, unit)]
    if unit.frightened_of and 'frightened' in unit.conditions:
        turned = source_unit(game,unit.frightened_of)
        if turned is not None and all(turned.id != other.id for other in rows):
            rows.append(turned)
    return rows


def _distance(game, actor: Unit, cell, source: Unit) -> int:
    from game_botanical_scene_elapsed import historical_fear_distance
    historical = historical_fear_distance(game, actor, cell, source)
    if historical is not None:
        return historical
    if getattr(game, '_botanical_scene_owner', None) is not None:
        from game_botanical_scene_elapsed import refuse_unjoined_foreign_fog_forecast
        refuse_unjoined_foreign_fog_forecast(game)
        from game_botanical_support_actions import actual_ground_forecast_distance
        return actual_ground_forecast_distance(game, actor, tuple(cell), source)
    if game.botanical_context is not None:
        from adventure.botanical_geometry import footprint_distance_feet
        probe = actor.model_copy(update={'position': actor.position.model_copy(
            update={'x': cell[0], 'y': cell[1]})})
        return footprint_distance_feet(game.botanical_context.geometry, probe, source)
    cells = [(cell[0] + dx, cell[1] + dy) for dx in range(actor.footprint_w)
             for dy in range(actor.footprint_h)]
    return min(max(abs(x - sx), abs(y - sy)) for x, y in cells
               for sx, sy in source.occupied_cells())


def fear_approach_prefix(game, actor: Unit, path) -> int:
    """The first closer edge is illegal even when the caster is out of sight."""
    sources = frightened_sources(game, actor)
    if (sources and getattr(game, '_botanical_scene_owner', None) is not None
            and type(path) in (list, tuple) and len(path) > 1):
        from game_botanical_ground_forecast import run_ground_forecast_search
        return run_ground_forecast_search(game, actor,
            lambda forecast: _fear_approach_prefix(game, actor, path, sources, forecast=forecast),
            change_error='fear_actual_prefix_observation_changed')
    return _fear_approach_prefix(game, actor, path, sources)


def _fear_approach_prefix(game, actor: Unit, path, sources, *, forecast=None) -> int:
    distance = ((lambda cell, source: forecast.distance(tuple(cell), source)) if forecast is not None
                else (lambda cell, source: _distance(game, actor, cell, source)))
    for index, (a, b) in enumerate(zip(path, path[1:]), 1):
        if any(distance(b, source) < distance(a, source) for source in sources):
            return index - 1
    return max(0, len(path) - 1)


def _known_risks(game, actor, a, b) -> frozenset[str]:
    if getattr(game, '_botanical_scene_owner', None) is not None:
        from game_botanical_scene_elapsed import refuse_unjoined_foreign_fog_forecast
        refuse_unjoined_foreign_fog_forecast(game)
        from game_botanical_support_actions import actual_ground_forecast_risks
        return actual_ground_forecast_risks(game, actor, tuple(a), tuple(b))
    from game_botanical_scene_elapsed import detached_native_fear_known_risks
    detached=detached_native_fear_known_risks(game,actor,a,b)
    if detached is not None:
        return detached
    """Only actual observed OA and live first-entry Web risks; no trap oracle."""
    from srd.hide import observer_can_see, would_have_los
    from srd.opportunity import opportunity_observers
    from game_visibility import sight_cells
    from los import occluder_cells
    before = actor.model_copy(update={'position': actor.position.model_copy(update={'x': a[0], 'y': a[1]})})
    after = actor.model_copy(update={'position': actor.position.model_copy(update={'x': b[0], 'y': b[1]})})
    if game.botanical_context is not None:
        from srd.grapple import held_by
        carried = {u.id for u in held_by(actor, game.units.values())} if actor.dragging else set()
        roster = [u for u in game.units.values() if u.id not in carried]
        hook = getattr(game, '_botanical_opportunity_hits', None)
        if hook is None:
            raise ValueError('Botanical Fear movement requires its live opportunity consumer.')
        # The route edge supplies forecast geometry. Departure sight validates
        # the actual mover and constructs its own geometry-only probe.
        observers = [other for _, group in hook(actor, [a, b], roster) for other in group]
    else:
        observers = opportunity_observers(before, a, b, game.units.values())
    risks = {f'oa:{other.id}' for other in observers
             if observer_can_see(before, other, game.units.values())
             and would_have_los(before, other, game.units.values())}
    if 'restrained' not in actor.condition_immunities:
        visible = sight_cells(game.grid.width, game.grid.height, a,
            frozenset(occluder_cells(game.units.values(), actor.id, '')),
            frozenset(actor.obscured_cells), 'blindsight' in actor.senses) - actor.unlit_cells
        if 'blinded' in actor.conditions or 'unconscious' in actor.conditions:
            visible = set()
        for _owner, area in game._web_areas():
            cells = {(t.x, t.y) for t in area.tiles}
            if (not cells.intersection(before.occupied_cells())
                    and cells.intersection(after.occupied_cells())
                    and area.triggered.get(actor.id) != game.web_turn_serial
                    and cells.intersection(after.occupied_cells()).intersection(visible)):
                risks.add(f'web:{area.id}')
    return frozenset(risks)


def safest_fear_route(game, actor: Unit, source: Unit, budget: float) -> PathResult | None:
    """Reviewed risky-route fallback, using actual grounded movement primitives.

    User: prefer hazard-free routes; take the least dangerous legal route if
    every away route has risk. Rank distinct observed risk events, then greatest
    source distance, then real cost, destination and path. A hazardous legal
    route is not 'nowhere'. This is not a general danger/hidden-trap simulator.
    """
    if getattr(game, '_botanical_scene_owner', None) is not None:
        from game_botanical_ground_forecast import run_ground_forecast_search
        return run_ground_forecast_search(game, actor,
            lambda forecast: _safest_fear_route(game, actor, source, budget, forecast=forecast),
            change_error='fear_actual_route_observation_changed')
    return _safest_fear_route(game, actor, source, budget)


def _safest_fear_route(game, actor: Unit, source: Unit, budget: float, *, forecast=None) -> PathResult | None:
    from combat import facing_toward
    from grid import step_cost
    from srd.mastery import effective_speed
    if type(budget) not in (int, float) or not math.isfinite(budget) or budget < 0:
        raise ValueError('Fear movement needs a finite nonnegative budget.')
    if actor.dead or incapacitated(actor) or effective_speed(actor) <= 0 or budget <= 0:
        return None
    if actor.movement_mode != 'ground' or actor.flight_altitude_feet:
        raise ValueError('Measured flying Fear movement requires its live flight graph.')
    start = (actor.position.x, actor.position.y)
    frame = None
    if game.botanical_context is not None:
        from adventure.botanical_navigation import navigation_frame, _neighbors, _legal_origin
        frame = navigation_frame(game, actor)
        edges = lambda cell: ((edge.end, edge.cost) for edge in _neighbors(frame, cell))
        standing = lambda cell: _legal_origin(frame, cell, standing=True)
    else:
        grid, blocked, no_stand, hard = game._movement_context(actor)
        edges = lambda cell: (((x, y), grid.hop_cost(cell, (x, y), difficult=hard))
            for x, y, _, _ in grid.neighbors(*cell, blocked))
        standing = lambda cell: cell not in no_stand
    sources = frightened_sources(game, actor)
    if all(other.id != source.id for other in sources):
        sources.append(source)
    # The enclosing measured observation proves one unchanged graph at both
    # boundaries. Repeated labels may ask about the same cell or edge; retain
    # only these scalar query results for this search, never between searches.
    measured = getattr(game, '_botanical_scene_owner', None) is not None
    distances, edge_risks = {}, {}

    def distance(cell, other):
        if not measured:
            return _distance(game, actor, cell, other)
        key = tuple(cell), id(other)
        if key not in distances:
            distances[key] = (forecast.distance(tuple(cell), other) if forecast is not None
                             else _distance(game, actor, cell, other))
        return distances[key]

    def known_risks(before, after):
        if not measured:
            return _known_risks(game, actor, before, after)
        key = tuple(before), tuple(after)
        if key not in edge_risks:
            edge_risks[key] = (forecast.risks(tuple(before), tuple(after)) if forecast is not None
                              else _known_risks(game, actor, before, after))
        return edge_risks[key]
    # Labels retain distinct risks: a slightly longer path can avoid an OA
    # while still spending the same real turn's movement capacity.
    queue = [(0.0, start, (), (start,))]
    best = {(start, ()): 0.0}
    routes = []
    while queue:
        cost, cell, risks, path = heapq.heappop(queue)
        if best.get((cell, risks)) != cost:
            continue
        if cell != start and standing(cell) and distance(cell, source) > distance(start, source):
            routes.append((len(risks), -distance(cell, source), cost, cell, path))
        for dest, delta in edges(cell):
            if cost + delta > budget + 1e-6 or any(
                distance(dest, other) < distance(cell, other) for other in sources):
                continue
            next_risks = tuple(sorted(set(risks) | known_risks(cell, dest)))
            key = dest, next_risks
            if cost + delta >= best.get(key, float('inf')) - 1e-9:
                continue
            best[key] = cost + delta
            heapq.heappush(queue, (cost + delta, dest, next_risks, (*path, dest)))
    if not routes:
        return None
    _, _, cost, _, path = min(routes)
    return PathResult(cost, list(path), [facing_toward(a, b) for a, b in zip(path, path[1:])])


class C5FearMixin:
    def _fear_area_shape(self, caster: Unit, aim: Vec2) -> list[Vec2]:
        """30-foot Cone with current clear-path geometry; each footprint once."""
        from los import has_los, occluder_cells
        origin = caster.position.x, caster.position.y
        dx, dy = aim.x - origin[0], aim.y - origin[1]
        length = math.hypot(dx, dy)
        if not length:
            raise ValueError('Choose a direction away from the caster.')
        blockers = occluder_cells((u for u in self.units.values() if u.controller == 'scenery'), caster.id, '')
        result = []
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                along = ((x - origin[0]) * dx + (y - origin[1]) * dy) / length
                across = abs((x - origin[0]) * dy - (y - origin[1]) * dx) / length
                if (0 < along <= 6.001 and across <= along / 2 + .001
                        and (x, y) not in blockers and has_los(origin, (x, y), blockers)):
                    result.append(Vec2(x=x, y=y))
        return result

    def _cast_c5_fear(self, caster: Unit, ability: AbilityDef, action: CastAction):
        """Explicit dispatch after normal turn/access/paid-rank enablement."""
        if ability.id != 'fear':
            return None
        if action.effect_color is not None or action.target_id is not None or action.target_ids is not None:
            raise ValueError('Fear affects every creature in its Cone.')
        if action.target is not None:
            # Selection is free; confirmation recomputes occupants from actual
            # current positions. It cannot silently exclude allies or downed.
            if action.target not in self._area_aim_tiles(caster, ability) or action.target == Vec2(x=caster.position.x, y=caster.position.y):
                raise ValueError('Choose a direction in range with a clear path.')
            self.armed_action_id, self.status_aim = 'fear', action.target
        aim = getattr(self, 'status_aim', None)
        if aim is None or self.armed_action_id != 'fear':
            raise ValueError('Choose a Fear Cone first.')
        cells = self._fear_area_shape(caster, aim)
        occupied = {(cell.x, cell.y) for cell in cells}
        targets = [u for u in self.units.values() if not u.dead and u.controller != 'scenery'
                   and occupied.intersection(u.occupied_cells())]
        self.selected_target_ids = [u.id for u in targets]
        if not action.confirm:
            return self.to_state()
        plans = {target.id: held_drop_plan(self, target) for target in targets}
        if not any(plan.slots or ('frightened' not in self.units[uid].condition_immunities
                and not protected_condition(self.units[uid], caster, 'frightened')) for uid, plan in plans.items()):
            raise ValueError('No creature in this Cone can be affected.')
        if any(charmed_by(caster, target) for target in targets):
            raise ValueError('Charmed creatures cannot harm their charmer.')
        from srd.metamagic import begin
        begin(self, caster, ability, targets=targets)
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, targets)
        dc = unit_spell_save_dc(caster, 'fear')
        for target in targets:
            if self._status_save(target, 'WIS', dc, condition='frightened', source=caster,
                                 metamagic=caster.metamagic_cast):
                continue
            drop_held_items(self, target, plans[target.id])
            if 'frightened' in target.condition_immunities or protected_condition(target, caster, 'frightened'):
                continue
            remove_status(target, spell='fear', source=caster.id)
            target.status_sources.append(FearSource(source=caster.id, side=caster.controller,
                conditions=['frightened'], rounds=ability.duration_rounds, dc=dc,
                metamagic=dict(caster.metamagic_cast), slot=ability.slot_level).model_dump())
            sync_status(target)
        # Remove saved/immune targets from the source's actual concentration
        # ownership; no failed rows means no maintained effect.
        caster.concentration_target_ids = [u.id for u in targets if any(
            row.get('spell') == 'fear' and row.get('source') == caster.id for row in u.status_sources)]
        if not caster.concentration_target_ids:
            self._end_concentration(caster.id)
        self._push_log('spell', actor=caster.name, text=f'{caster.name} casts Fear.')
        self._disarm()
        self._queue_ability_playback(caster, targets[0], ability=ability, outcome='hit',
            target_ids=[u.id for u in targets], impact=ImpactSpec(style='buff', asset='fear',
                origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells))
        return self.to_state()

    def _start_fear_turn(self, actor: Unit) -> bool:
        """Queue one compelled Dash/move after the actual start-of-turn reset.

        Compelled use of its own movement is ordinary movement: OA, Web,
        discovery and paid movement remain live. It is not the teleport-like
        physical forced-movement exemption used for a Push.
        """
        sources = active_fear_sources(self, actor)
        if not sources:
            return False
        source = source_unit(self, sources[0].source)
        boundary = (self.round_number, self.initiative_index, self.active_side, actor.id)
        ongoing = getattr(self, '_fear_turn', None)
        if ongoing is not None and ongoing.boundary == boundary:
            return True
        from srd.mastery import effective_speed
        budget = actor.movement_remaining + (effective_speed(actor) if actor.action_available or actor.extra_action else 0)
        route = safest_fear_route(self, actor, source, budget)
        self._fear_turn = FearTurnContinuation(actor.id, source.id, boundary)
        if route is None:
            return True
        if fear_requires_dash(actor, affected=True, has_safest_route=True):
            self._spend_dash(actor)
        self._queue_fear_walk(actor, route)
        return True

    def _queue_fear_walk(self, actor: Unit, route: PathResult) -> None:
        from game_playback import PendingMove
        path, facings = self._discovery_path(actor, route.path, route.facings)
        ids = getattr(self, '_fear_walk_ids', set())
        for event in self._walk_events_with_oa(actor, path, facings, cancellable=False):
            if isinstance(event, PendingMove):
                event.id = self._next_playback_id()
                ids.add(event.id)
            self._fear_walk_ids = ids
            self._enqueue(event)

    def _fear_walk_live(self, pending, actor: Unit) -> bool:
        """Only retained compelled beats need a still-live Fear source."""
        if pending.id not in getattr(self, '_fear_walk_ids', set()):
            return True
        return bool(active_fear_sources(self, actor)) and fear_approach_prefix(
            self, actor, pending.path) > 0

    def _resume_fear_turn(self) -> Literal['none', 'queued', 'complete', 'released']:
        """Continue after actual discovery/interrupts without granting a new Dash.

        Root calls this only after playback/decisions drain, before its normal
        automatic turn completion. A new observed risk may change the next
        route; consumed cost stays consumed. Source loss releases the creature
        from compulsion; ordinary remaining turn resources stay authoritative.
        """
        ongoing = getattr(self, '_fear_turn', None)
        if ongoing is None or ongoing.done:
            return 'none'
        actor = self.units.get(ongoing.actor_id)
        if actor is None or actor.dead:
            ongoing.done = True
            return 'complete'
        boundary = (self.round_number, self.initiative_index, self.active_side, actor.id)
        if boundary != ongoing.boundary:
            ongoing.done = True
            return 'none'
        rows = active_fear_sources(self, actor)
        if not rows:
            ongoing.done = True
            return 'released'
        route = safest_fear_route(self, actor, source_unit(self,rows[0].source), actor.movement_remaining)
        if route is None:
            return 'complete'
        self._queue_fear_walk(actor, route)
        return 'queued'

    def _end_fear_turn(self, actor: Unit) -> None:
        """One retry per actual end boundary, never per refresh/playback beat."""
        boundary = (self.round_number, self.initiative_index, self.active_side, actor.id)
        completed = getattr(self, '_fear_ended', set())
        if boundary in completed:
            return
        completed.add(boundary)
        self._fear_ended = completed
        for row in active_fear_sources(self, actor):
            source = source_unit(self,row.source)
            if fear_retry_due(actor, affected=True, source_visible=fear_source_visible(self, actor, source)):
                if self._status_save(actor, 'WIS', row.dc, condition='frightened', source=source, metamagic=row.metamagic):
                    remove_status(actor, spell='fear', source=source.id)
                    source.concentration_target_ids = [uid for uid in source.concentration_target_ids if uid != actor.id]
                    if not source.concentration_target_ids:
                        self._end_concentration(source.id)
        continuation = getattr(self, '_fear_turn', None)
        if continuation is not None and continuation.actor_id == actor.id:
            continuation.done = True
