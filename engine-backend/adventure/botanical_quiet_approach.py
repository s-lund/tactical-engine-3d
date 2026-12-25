"""Pure actual ground approach planning; no position or resource consumer.

Movement/Other Creatures p14, Climbing/Crawling pp178-179 and Speed p188,
rules/SRD_CC_v5.2.pdf; NOTICE. Source-v5 supplies the minimum-one-round quiet
clock policy. Root owns genuine Source/Work frame installation and execution.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import math
from typing import Annotated, Literal, TYPE_CHECKING

from pydantic import Field, ValidationInfo, field_validator, model_validator

from adventure.botanical_geometry import BotanicalArenaContext
from adventure.candidate import Digest, Id, Strict
from consumables import ConsumableStock
from grid import NEIGHBOR_STEPS
from models import CharacterRecord, Facing, Unit
from srd.feature_rules import incapacitated
from srd.mastery import effective_speed

if TYPE_CHECKING:
    from adventure.botanical_volume_navigation import VolumeGroundFrame
    from game import GameSession

Nonnegative = Annotated[int, Field(ge=0)]
Cost = Annotated[float, Field(ge=0)]


class GroundApproachPoint(Strict):
    """Required actual grid/supported feet; no floor or coordinate defaults."""
    model_config = {**Strict.model_config, 'frozen': True}
    x: Nonnegative
    y: Nonnegative
    z: Literal[0]
    support_feet: Nonnegative


class GroundApproachEdge(Strict):
    model_config = {**Strict.model_config, 'frozen': True}
    start: GroundApproachPoint
    end: GroundApproachPoint
    facing: Facing
    kind: Literal['walk', 'climb']
    link_id: Id | None
    cost_squares: Cost


class QuietGroundApproachPlan(Strict):
    """An immutable proposal, never a movement allowance or durable Unit owner."""
    model_config = {**Strict.model_config, 'frozen': True}
    hero_id: Annotated[str, Field(min_length=1)]
    encounter_id: Id
    location: Id
    geometry_sha256: Digest
    frame_sha256: Digest
    path: Annotated[tuple[GroundApproachPoint, ...], Field(min_length=1)]
    edges: tuple[GroundApproachEdge, ...]
    cost_squares: Cost
    cost_feet: Cost
    effective_speed_feet: Annotated[float, Field(gt=0)]
    duration_rounds: Annotated[int, Field(ge=1)]

    @field_validator('path', 'edges', mode='before')
    @classmethod
    def json_arrays_are_immutable_tuples(cls, value, info: ValidationInfo):
        # Strict's inherited before-validator materializes JSON arrays as lists.
        # JSON has no tuple spelling; Python callers still require real tuples.
        return tuple(value) if info.mode == 'json' and type(value) is list else value

    @model_validator(mode='after')
    def consistent_path_and_clock(self):
        if (len(self.path) != len(self.edges) + 1
                or any((edge.start, edge.end) != (a, b)
                       for edge, a, b in zip(self.edges, self.path, self.path[1:]))
                or any(edge.cost_squares <= 0 for edge in self.edges)
                or self.cost_squares != sum(edge.cost_squares for edge in self.edges)
                or self.cost_feet != self.cost_squares * 5
                or self.duration_rounds != _duration(self.cost_feet, self.effective_speed_feet)):
            raise ValueError('quiet_approach_inconsistent_plan')
        return self


def _digest(value) -> str:
    def scalars(item):
        if isinstance(item, (set, frozenset)):
            return sorted(item)
        raise TypeError('quiet_approach_non_scalar_frame')
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=False, allow_nan=False, default=scalars).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def _duration(cost_feet: float, speed_feet: float) -> int:
    ratio = cost_feet / speed_feet
    if not math.isfinite(ratio):
        raise ValueError('quiet_approach_nonfinite_round_forecast')
    return max(1, math.ceil(ratio))


def _actual_frame(game: GameSession, actor: Unit, expected: BotanicalArenaContext):
    from game import GameSession
    from adventure.botanical_volume_navigation import volume_ground_frame
    if (not isinstance(game, GameSession) or not isinstance(actor, Unit)
            or game.units.get(actor.id) is not actor or actor.controller != 'player'
            or not isinstance(expected, BotanicalArenaContext)):
        raise ValueError('quiet_approach_actual_game_hero_context_required')
    if (not isinstance(game.botanical_context, BotanicalArenaContext)
            or game.botanical_context != expected
            or game.arena_encounter_id != expected.encounter_id):
        raise ValueError('quiet_approach_stale_context')
    stock = game.consumable_stock
    record = stock.characters.get(actor.id) if isinstance(stock, ConsumableStock) else None
    if not isinstance(record, CharacterRecord) or record.id != actor.id:
        raise ValueError('quiet_approach_actual_personal_record_required')
    if incapacitated(actor):
        raise ValueError('quiet_approach_hero_cannot_move')
    if (any(not isinstance(unit, Unit) or type(unit.position.z) is not int
            or unit.position.z != 0 for unit in game.units.values())
            or type(actor.movement_max) not in (int, float)
            or not math.isfinite(actor.movement_max)):
        raise ValueError('quiet_approach_invalid_actual_unit_fields')
    speed = float(effective_speed(actor) * 5)
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError('quiet_approach_positive_actual_speed_required')
    # This released frame owns actual body/support/terrain/climb/crawl rules.
    # It also refuses airborne actors and unsupported dragging/held companions.
    frame = volume_ground_frame(game, actor, movement_kind='ordinary')
    if frame.unavailable:
        raise ValueError('quiet_approach_hero_cannot_move')
    return frame, speed


def _point(frame: VolumeGroundFrame, cell) -> GroundApproachPoint:
    from adventure.botanical_navigation import NavigationBody, _height
    body = NavigationBody(frame.actor.id, (frame.actor.x, frame.actor.y),
                          frame.actor.width, frame.actor.height)
    return GroundApproachPoint(x=cell[0], y=cell[1], z=0,
                               support_feet=_height(frame.context, body, cell))


def _search_allowance(frame: VolumeGroundFrame) -> float:
    """Finite bound for any simple shortest route on the actual positive graph.

    There are at most N declared supported origins. A positive-cost shortest
    route is simple and uses at most N-1 edges; none costs more than the actual
    largest legal released edge. This is a search bound, never fresh movement.
    """
    from adventure.botanical_volume_navigation import volume_ground_edge
    origins = {(x, y) for x, y, _ in frame.context.surfaces}
    largest = 0.
    for start in sorted(origins):
        candidates = [(start[0] + dx, start[1] + dy) for dx, dy, _, _ in NEIGHBOR_STEPS]
        for link in frame.context.links:
            if frame.actor.width == frame.actor.height == link.footprint:
                if start == link.start:
                    candidates.append(link.end)
                elif start == link.end:
                    candidates.append(link.start)
        for end in dict.fromkeys(candidates):
            edge = volume_ground_edge(frame, start, end)
            if edge is None:
                continue
            if not math.isfinite(edge.cost) or edge.cost <= 0:
                raise ValueError('quiet_approach_invalid_released_edge_cost')
            largest = max(largest, edge.cost)
    allowance = max(0, len(origins) - 1) * largest
    if not math.isfinite(allowance):
        raise ValueError('quiet_approach_invalid_search_bound')
    return allowance


def plan_quiet_ground_approach(game: GameSession, actor: Unit,
                               endpoint: GroundApproachPoint, *,
                               expected_origin: GroundApproachPoint,
                               expected_context: BotanicalArenaContext) -> QuietGroundApproachPlan:
    """Plan to the explicitly chosen endpoint from the actual retained origin.

    No adjacent-endpoint selection, movement, turn reset, time, resource spend,
    roll or durable position write occurs. Root must validate its actual Work/
    Source ownership and revalidate this plan before executing charged ticks.
    """
    from adventure.botanical_volume_navigation import volume_ground_reachable
    if not isinstance(endpoint, GroundApproachPoint) or not isinstance(expected_origin, GroundApproachPoint):
        raise ValueError('quiet_approach_typed_points_required')
    endpoint = GroundApproachPoint.model_validate(endpoint.model_dump())
    expected_origin = GroundApproachPoint.model_validate(expected_origin.model_dump())
    frame, speed = _actual_frame(game, actor, expected_context)
    if _point(frame, (frame.actor.x, frame.actor.y)) != expected_origin:
        raise ValueError('quiet_approach_stale_origin')
    cell = endpoint.x, endpoint.y
    if _point(frame, cell) != endpoint:
        raise ValueError('quiet_approach_stale_endpoint_support')
    route = volume_ground_reachable(frame, _search_allowance(frame)).get(cell)
    if route is None:
        raise ValueError('quiet_approach_endpoint_unreachable')
    # Preserve the actual Game's existing path filter; no new Fear policy.
    from game_c5_fear import fear_approach_prefix
    if fear_approach_prefix(game, actor, route.path) != len(route.path) - 1:
        raise ValueError('quiet_approach_frightened_path_unavailable')
    points = tuple(_point(frame, point) for point in route.path)
    edges = tuple(GroundApproachEdge(start=points[i], end=points[i + 1],
        facing=edge.facing, kind=edge.kind, link_id=edge.link_id,
        cost_squares=float(edge.cost)) for i, edge in enumerate(route.edges))
    cost = float(route.cost)
    geometry = expected_context.geometry.model_dump(mode='json')
    return QuietGroundApproachPlan(hero_id=actor.id, encounter_id=expected_context.encounter_id,
        location=expected_context.location, geometry_sha256=_digest(geometry),
        frame_sha256=_digest({'frame': asdict(frame), 'speed_feet': speed,
                             'location': expected_context.location}),
        path=points, edges=edges, cost_squares=cost, cost_feet=cost * 5,
        effective_speed_feet=speed, duration_rounds=_duration(cost * 5, speed))


def revalidate_quiet_ground_approach(plan: QuietGroundApproachPlan,
                                     game: GameSession, actor: Unit) -> QuietGroundApproachPlan:
    """Reject changed actual spatial facts; this never executes the proposal."""
    if not isinstance(plan, QuietGroundApproachPlan):
        raise ValueError('quiet_approach_typed_plan_required')
    plan = QuietGroundApproachPlan.model_validate(plan.model_dump())
    fresh = plan_quiet_ground_approach(game, actor, plan.path[-1],
        expected_origin=plan.path[0], expected_context=game.botanical_context)
    if fresh != plan:
        raise ValueError('quiet_approach_stale_plan')
    return fresh
