"""Source-owned measured Fireball; Fireball131, Targets106, Cover15,
Area177/Sphere188, Web174, rules/SRD_CC_v5.2.pdf; see NOTICE.

The shared Fireball/Burn consumers retain payment, saves, damage and ignition.
Only actual geometry is derived here; no planar origin Unit or copied body can
grant admission. The separately reviewed measured sphere sampling is unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import TYPE_CHECKING

from adventure.botanical_spell_volumes import (
    ActualSpellVolume, _EPS, energy_reaches, layer_exposed,
)
from game_c5_fireball import (
    FireballCreature, FireballPoint, FireballVolume, FireballWebContact,
    _ordinary_authored_fireball_context,
)
from models import MeasuredEffectPoint, Vec2

if TYPE_CHECKING:
    from adventure.botanical_flight import FlightBody, FlightContext
    from game import GameSession
    from game_botanical_scene_runtime import _SceneOwner
    from models import Unit


@dataclass(frozen=True)
class _Frame:
    owner: _SceneOwner
    context: FlightContext
    bodies: dict[str, FlightBody]


def _frame(game: GameSession, caster: Unit | None = None) -> _Frame:
    """Read exact current Source/Work/body facts, with no mutation or forecast."""
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from adventure.botanical_scene_positions import (
        _actual_game, _source, current_native_scene_authority,
    )
    from adventure.district import Work
    from game import GameSession
    from game_botanical_scene_runtime import _owner
    from models import Unit

    if not isinstance(game, GameSession):
        raise ValueError('measured_fireball_actual_game_required')
    owner = _owner(game)
    if (type(owner.work) is not Work or type(game.rng) is not random.Random
            or owner.work.game is not game or owner.work.rng is not game.rng):
        raise ValueError('measured_fireball_actual_work_rng_required')
    state, context = owner.work.state, game.botanical_context
    _actual_game(owner.program, state, game, location=context.location,
                encounter_id=context.encounter_id, geometry=context.geometry)
    encounter, _, _ = _source(owner.program, state, context.location,
                             context.encounter_id, context.geometry)
    if caster is None:
        caster = next((game.units[key] for key in state.party.units
                       if key in game.units), None)
    if (not isinstance(caster, Unit) or game.units.get(caster.id) is not caster
            or caster.id not in state.party.units or caster.controller != 'player'):
        raise ValueError('measured_fireball_exact_owned_caster_required')
    native_ids = {row.actor for row in encounter.combatants}
    actual_native = {key for key, unit in game.units.items() if unit.controller == 'ai'}
    if not actual_native <= native_ids:
        raise ValueError('measured_fireball_source_native_membership_required')
    if state.mode != 'combat':
        native = current_native_scene_authority(owner.program, state)
        required = {unit.id: unit for unit in (*native.units, *native.dead_bodies)}
        if (actual_native != set(required)
                or any(game.units.get(key) is not unit for key, unit in required.items())):
            raise ValueError('measured_fireball_exact_quiet_native_owner_required')
    physical, body, others = runtime_body_facts(game, caster, require_hero=True)
    bodies = {row.id: row for row in (body, *others)}
    if len(bodies) != 1 + len(others):
        raise ValueError('measured_fireball_unique_actual_body_required')
    # Altitude metadata alone is not a Fly effect or a flight resource grant.
    from game_botanical_flight_sources import checked_fly_source
    for key in state.party.units:
        unit = game.units[key]
        if unit.movement_mode == 'flight' and checked_fly_source(game, unit) is None:
            raise ValueError('measured_fireball_actual_fly_source_required')
    _body_contacts(game, owner, bodies)
    return _Frame(owner, physical, bodies)


def _body_contacts(game, owner, bodies):
    """Read existing fall provenance without pruning it during a preview.

    Other Creatures/Falling, rules/SRD_CC_v5.2.pdf. This admits no new overlap;
    the exact existing settled-fall ledger remains the sole exception owner.
    """
    from adventure.botanical_scene_positions import body_row, bodies_intersect
    from game_botanical_scene_runtime import _FallLedger, _closed_event_frame, _same_space
    rows = tuple(body_row(row) for row in bodies.values())
    pairs = [(a, b) for index, a in enumerate(rows) for b in rows[index + 1:]
             if bodies_intersect(a, b)]
    if any(a.side == 'scenery' or b.side == 'scenery' for a, b in pairs):
        raise ValueError('measured_fireball_solid_body_intersection')
    party = owner.work.state.party.units
    required = {tuple(sorted((a.id, b.id))) for a, b in pairs
                if a.id in party or b.id in party}
    if not required:
        return
    ledger = getattr(game, '_botanical_fall_ledger', None)
    if type(ledger) is not _FallLedger or ledger.owner is not owner:
        raise ValueError('measured_fireball_actual_fall_provenance_required')
    by_id, proven = {row.id: row for row in rows}, set()
    for event in ledger.events:
        _closed_event_frame(event, owner)
        actor = by_id.get(event.actor_after.id)
        if (event.location != owner.location or event.encounter_id != owner.encounter_id
                or event.source_sha256 != owner.source_sha256
                or actor is None or not _same_space(actor, event.actor_after)):
            continue
        for prior in event.intersecting_after:
            actual = by_id.get(prior.id)
            if (actual is not None and _same_space(actual, prior)
                    and bodies_intersect(actor, actual)):
                proven.add(tuple(sorted((actor.id, actual.id))))
    if not required <= proven:
        raise ValueError('measured_fireball_unproven_body_intersection')


def _samples(body):
    from los import tile_samples
    return tuple((x * 5, y * 5, body.foot_feet + 5)
                 for cell in _cells(body) for x, y in tile_samples(cell))


def _cells(body):
    return tuple((x, y) for x in range(body.x, body.x + body.width)
                 for y in range(body.y, body.y + body.height))


def _obstacles(game, frame, caster, *, excluding=()):
    """Same released obstacle/degree mapping, with actual support/body feet.

    The blast point has no body. In particular the real caster can obstruct
    another recipient's rays; excluding the emitter would fabricate an opening.
    """
    from adventure.botanical_sight import _boxes
    from los import BUSH_KINDS
    geometry = game.botanical_context.geometry
    ceiling = geometry.ceiling_feet or 20
    rows = [('total', _boxes(((p.x, p.y) for p in geometry.blocked_cells), 0, ceiling))]
    rows.append(('total', tuple(box for p in geometry.surfaces if p.height_feet
                for box in _boxes(((p.x, p.y),), 0, p.height_feet))))
    rows.extend((degree, _boxes((tuple(map(int, key.split(','))),), 0, ceiling))
                for key, degree in caster.terrain_cover.items() if degree != 'none')
    for key, body in frame.bodies.items():
        if key in excluding:
            continue
        unit = game.units[key]
        degree = unit.cover_degree
        if degree is None:
            degree = ('half' if unit.controller != 'scenery' or unit.kind == 'grain_sacks'
                      else 'none' if unit.kind in BUSH_KINDS else 'total')
        if degree != 'none':
            rows.append((degree, _boxes(_cells(body), body.foot_feet,
                                       body.foot_feet + body.body_feet)))
    return tuple(rows)


def _totals(rows):
    return tuple(box for degree, boxes in rows if degree == 'total' for box in boxes)


def _point(game, frame, caster, ability, aim):
    from adventure.botanical_sight import _hits
    if type(aim) is not FireballPoint:
        raise ValueError('measured_fireball_typed_aim_required')
    aim = FireballPoint.model_validate(aim.model_dump())
    supports = {(x, y): feet for x, y, feet in frame.context.surfaces}
    floor = supports.get((aim.x, aim.y))
    if (floor is None or aim.height_feet % 5 or aim.height_feet < floor
            or frame.context.ceiling_feet is not None
            and aim.height_feet > frame.context.ceiling_feet):
        raise ValueError('measured_fireball_legal_measured_aim_required')
    for body in frame.bodies.values():
        if (body.side == 'scenery' and (aim.x, aim.y) in _cells(body)
                and body.foot_feet <= aim.height_feet < body.foot_feet + body.body_feet):
            raise ValueError('measured_fireball_aim_inside_source_solid')
    source = frame.bodies[caster.id]
    distance = min(max(5 * abs(x - aim.x), 5 * abs(y - aim.y),
                       abs(source.foot_feet - aim.height_feet)) for x, y in _cells(source))
    origin = ((aim.x + .5) * 5, (aim.y + .5) * 5, aim.height_feet)
    blockers = _totals(_obstacles(game, frame, caster, excluding=(caster.id,)))
    endpoint = (*origin[:2], origin[2] + _EPS)
    if distance > ability.range_feet or not any(
            not any(_hits(start, endpoint, box) for box in blockers)
            for start in _samples(source)):
        raise ValueError('Choose a point in range with a clear path.')
    return origin


def _spell_volume(caster, aim, origin):
    # Independently released Fireball adapter, never generic SUPPORTED admission.
    return ActualSpellVolume(ability_id='fireball', source_id=caster.id,
        shape='sphere', origin=origin, aim=(aim.x, aim.y), extent_feet=20)


def measured_fireball_volume(game, caster, ability, aim):
    """Immutable membership from actual current bodies and Source contacts."""
    from adventure.botanical_effect_volumes import actual_floor_layers
    from adventure.botanical_object_burning import fireball_burning_candidates
    from adventure.botanical_sight import _cover
    if ability.id != 'fireball':
        raise ValueError('measured_fireball_exact_spell_required')
    frame = _frame(game, caster)
    origin = _point(game, frame, caster, ability, aim)
    volume = _spell_volume(caster, aim, origin)
    all_blocks = _totals(_obstacles(game, frame, caster))
    points = tuple(FireballPoint(x=x, y=y, height_feet=feet)
                   for x, y, feet in frame.context.surfaces
                   if volume.includes((x, y), feet)
                   and energy_reaches(volume, ((x + .5) * 5, (y + .5) * 5, feet), all_blocks))
    creatures = []
    for key, body in sorted(frame.bodies.items()):
        target = game.units[key]
        if target.dead or target.controller == 'scenery':
            continue
        rows = _obstacles(game, frame, caster, excluding=(key,))
        blocks = _totals(rows)
        if not any(volume.includes(cell, body.foot_feet) and energy_reaches(volume,
                   ((cell[0] + .5) * 5, (cell[1] + .5) * 5, body.foot_feet), blocks)
                   for cell in _cells(body)):
            continue
        cover = _cover(((*origin[:2], origin[2] + _EPS),), _samples(body), rows)
        if cover != 'total':
            creatures.append(FireballCreature(unit_id=key,
                cover_bonus={'none': 0, 'half': 2, 'three_quarters': 5}[cover]))
    object_owner = game._object_owner()
    if (object_owner.program is not frame.owner.program
            or object_owner.state is not frame.owner.work.state
            or object_owner.burning_work is not frame.owner.work):
        raise ValueError('measured_fireball_exact_source_burn_work_required')
    candidates = fireball_burning_candidates(game, frame.owner.program, frame.owner.work)
    objects = []
    for key in candidates:
        target = game.units[key]
        placement = target.measured_placement
        blocks = _totals(_obstacles(game, frame, caster, excluding=(key,)))
        # Actual object's declared body is exposed through the existing layer
        # predicate. Neither its floor paint nor its name establishes contact.
        if any(layer_exposed(volume, cell, placement.foot_feet,
                             placement.body_feet, blocks) for cell in target.occupied_cells()):
            objects.append(key)
    contacts = []
    for source, area, cells, floor in actual_floor_layers(game):
        if area.ability_id != 'web':
            continue
        if game.units.get(source.id) is not source:
            raise ValueError('measured_fireball_exact_web_source_required')
        for x, y in sorted(cells):
            if (f'{x},{y}' not in area.burning_tiles
                    and layer_exposed(volume, (x, y), floor, 5, all_blocks)):
                contacts.append(FireballWebContact(source_id=source.id, area_id=area.id,
                    point=FireballPoint(x=x, y=y, height_feet=floor)))
    return FireballVolume(geometry='measured', aim=aim, cells=points,
        creatures=tuple(creatures), object_ids=tuple(objects), web_contacts=tuple(contacts))


def _uses_measured_fireball(game):
    """Only a proved ordinary authored floor delegates; failures stay measured."""
    try:
        _ordinary_authored_fireball_context(game)
    except ValueError:
        return True
    return False


class BotanicalFireballVolumeMixin:
    """Install ahead of the unchanged paid C5 Fireball resolver."""

    def _measured_fireball_grid_guard(self, aim=None) -> bool:
        if not _uses_measured_fireball(self):
            return False
        _frame(self)
        return True

    def _measured_fireball_grid_aims(self, caster, ability):
        if not _uses_measured_fireball(self):
            return None
        frame = _frame(self, caster)
        points = []
        for x, y, floor in frame.context.surfaces:
            aim = FireballPoint(x=x, y=y, height_feet=floor)
            try:
                _point(self, frame, caster, ability, aim)
            except ValueError:
                continue
            points.append(Vec2(x=x, y=y))
        return points

    def _measured_fireball_volume(self, caster, ability, aim):
        if not _uses_measured_fireball(self):
            return None
        return measured_fireball_volume(self, caster, ability, aim)

    def _fireball_live_web_contact(self, contact):
        from adventure.botanical_effect_volumes import actual_floor_layers
        _frame(self)
        return any(area.ability_id == 'web' and source.id == contact.source_id
                   and area.id == contact.area_id and (contact.point.x, contact.point.y) in cells
                   and contact.point.height_feet == floor
                   and f'{contact.point.x},{contact.point.y}' not in area.burning_tiles
                   for source, area, cells, floor in actual_floor_layers(self))

    def _fireball_preview_point(self, aim):
        previous = getattr(self, '_fireball_aim', None)
        if previous is not None and (previous.x, previous.y) == (aim.x, aim.y):
            return previous
        from adventure.botanical_sight import floor_point
        return FireballPoint(x=aim.x, y=aim.y,
            height_feet=floor_point(self.botanical_context, (aim.x, aim.y))[2])

    def _measured_fireball_area_shape(self, caster, ability, aim):
        if ability.id != 'fireball' or not _uses_measured_fireball(self):
            return None
        volume = self._fireball_volume(caster, ability, self._fireball_preview_point(aim))
        return [Vec2(x=p.x, y=p.y) for p in volume.cells]

    def _measured_fireball_area_occupants(self, caster, ability, aim):
        if ability.id != 'fireball' or not _uses_measured_fireball(self):
            return None
        volume = self._fireball_volume(caster, ability, self._fireball_preview_point(aim))
        return [self.units[key] for key in
                [*(hit.unit_id for hit in volume.creatures), *volume.object_ids]]

    def _normalize_measured_fireball_action(self, action):
        if not _uses_measured_fireball(self):
            return action
        if action.target is not None and action.target_height_feet is None:
            from adventure.botanical_sight import floor_point
            height = floor_point(self.botanical_context, (action.target.x, action.target.y))[2]
            # Normalize a protocol scalar, never a Unit, body or resource owner.
            return action.model_copy(update={'target_height_feet': height})
        return action

    def _wrap_measured_resolve_fireball(self, caster, ability, volume, proceed):
        if not _uses_measured_fireball(self):
            return proceed(volume)
        actual = self._fireball_volume(caster, ability, volume.aim)
        frame = _frame(self, caster)
        prior = getattr(self, '_measured_playback_origins', None)
        self._measured_playback_origins = {
            key: (body.x, body.y, body.foot_feet) for key, body in frame.bodies.items()}
        self._measured_fireball_resolution = (actual, dict(self._measured_playback_origins))
        try:
            return proceed(actual)
        finally:
            del self._measured_fireball_resolution
            if prior is None:
                del self._measured_playback_origins
            else:
                self._measured_playback_origins = prior

    def _finalize_measured_fireball_enqueue(self, pending):
        frozen = getattr(self, '_measured_fireball_resolution', None)
        if (frozen is None or getattr(pending, 'ability_id', None) != 'fireball'
                or not getattr(pending, 'resolved', False)):
            return
        volume, origins = frozen
        source_height = origins[pending.attacker_id][2]
        if pending.projectile is not None:
            pending.projectile = pending.projectile.model_copy(update={
                'origin_height_feet': source_height, 'target_height_feet': volume.aim.height_feet,
                'miss_end_height_feet': volume.aim.height_feet})
        if pending.impact is not None:
            points = [(p.x, p.y, p.height_feet) for p in volume.cells]
            points.extend(origins[hit.unit_id] for hit in volume.creatures)
            pending.impact = pending.impact.model_copy(update={
                'origin_height_feet': source_height, 'target_height_feet': volume.aim.height_feet,
                'points': [MeasuredEffectPoint(x=x, y=y, height_feet=feet)
                           for x, y, feet in dict.fromkeys(points)]})

    def _project_botanical_fireball_state(self, proceed):
        state = proceed()
        if self.armed_action_id != 'fireball' or not _uses_measured_fireball(self):
            return state
        caster = self.units.get(self.selected_unit_id)
        if caster is None:
            return state
        aim = getattr(self, '_fireball_aim', None)
        if aim is not None:
            from srd.abilities import get_ability
            ability = self._effective_ability(caster, get_ability('fireball'))
            volume = self._fireball_volume(caster, ability, aim)
            state.ability_points = [MeasuredEffectPoint(x=p.x, y=p.y, height_feet=p.height_feet)
                                    for p in volume.cells]
            state.status_aim_height_feet = aim.height_feet
        return state
