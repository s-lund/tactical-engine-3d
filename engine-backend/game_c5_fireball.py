"""Fireball consumers; Spell Descriptions p131, SRD_CC_v5.2.pdf; see NOTICE.

This mixin is installed explicitly by the shared Game owner. It grants no spell.
The ordinary grid adapter retains native geometry. Measured areas require the
Root-owned volume adapter; support heights and flight are never flattened.
"""
from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from models import ImpactSpec, ProjectileSpec, Unit, Vec2
from srd.abilities import AbilityDef, unit_spell_save_dc
from srd.c5_selected_spells import fireball_dice
from srd.c5_slots import slot_context
from srd.dice import Dice
from srd.saves import resolve_save
from srd.status import charmed_by, damage_after_traits


FIREBALL_ABILITY = AbilityDef(
    id='fireball', label='Fireball', kind='spell', cost='action', slot_level=3,
    concentration=False, duration_rounds=0, touch=False, multi_confirm=False,
    range_feet=150, max_targets=0, target_filter='area', icon='fireball',
    delivery='projectile', save_ability='DEX', requires_los=False,
    description='Action. Choose a point within 150 feet. Each creature in a '
    '20-foot-radius Sphere makes a Dexterity save: 8d6 Fire damage, half on success. '
    'Flammable objects that are not worn or carried start burning.')


class Closed(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)


class FireballPoint(Closed):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    height_feet: int = Field(default=0, ge=0)


class FireballCreature(Closed):
    unit_id: str = Field(min_length=1)
    # Cover p15 / Areas of Effect p176: protection from the blast origin.
    cover_bonus: Literal[0, 2, 5] = 0

    @field_validator('cover_bonus', mode='before')
    @classmethod
    def exact_cover(cls, value):
        if type(value) is not int:
            raise ValueError('Cover bonuses must be actual checked integers.')
        return value


class FireballWebContact(Closed):
    source_id: str = Field(min_length=1)
    area_id: str = Field(min_length=1)
    point: FireballPoint


class FireballVolume(Closed):
    """Root's shared geometry boundary; computed again on confirmation/replay.

    Each actual creature appears once. Cells are presentation projections only;
    they cannot substitute for measured creature or Web-contact membership.
    Objects must be actual authored flammable ground objects, not inventory.
    """
    geometry: Literal['ordinary_grid', 'measured']
    aim: FireballPoint
    cells: tuple[FireballPoint, ...]
    creatures: tuple[FireballCreature, ...] = ()
    object_ids: tuple[str, ...] = ()
    web_contacts: tuple[FireballWebContact, ...] = ()

    @model_validator(mode='after')
    def unique_members(self):
        ids = [hit.unit_id for hit in self.creatures]
        webs = [(hit.source_id, hit.area_id, hit.point) for hit in self.web_contacts]
        if (len(self.cells) != len(set(self.cells)) or len(ids) != len(set(ids))
                or len(self.object_ids) != len(set(self.object_ids))
                or set(ids).intersection(self.object_ids) or len(webs) != len(set(webs))
                or any(not key for key in self.object_ids)):
            raise ValueError('Fireball volume members must be unique actual identities.')
        if self.geometry == 'ordinary_grid' and any(
                point.height_feet for point in (self.aim, *self.cells,
                    *(hit.point for hit in self.web_contacts))):
            raise ValueError('Ordinary grid Fireball cannot flatten measured heights.')
        return self


class BurningObject(Closed):
    """One authoritative object snapshot, not a second mutable HP inventory.

    Root binds identity, authored HP/defenses, burning and the persisted marker.
    Burning p177 gives 1d4 Fire. The user accepted one tick per elapsed round,
    including quiet travel/rest, in place of an independent object turn.
    """
    object_id: str = Field(min_length=1)
    hp: int = Field(ge=0)
    hp_max: int = Field(ge=1)
    burning: bool
    last_tick_round: int = Field(ge=0)
    resistances: tuple[str, ...] = ()
    immunities: tuple[str, ...] = ()
    vulnerabilities: tuple[str, ...] = ()

    @model_validator(mode='after')
    def valid_hp(self):
        if self.hp > self.hp_max:
            raise ValueError('An object cannot exceed its actual maximum HP.')
        return self


def tick_burning_object(record: BurningObject, *, now_round: int, dice: Dice) -> BurningObject:
    """Apply only new elapsed rounds; no caster, actor or source-owned clocks.

    Damage p16-17: immunity, then resistance, then vulnerability, rounding down.
    Caller commits this returned snapshot atomically with the authoritative clock.
    """
    if type(now_round) is not int or now_round < record.last_tick_round:
        raise ValueError('The authoritative object clock cannot move backward.')
    hp = record.hp
    if record.burning and hp:
        for _ in range(now_round - record.last_tick_round):
            rolled = dice.roll(1, 4)
            amount = 0 if 'fire' in record.immunities else rolled
            if 'fire' in record.resistances:
                amount //= 2
            if 'fire' in record.vulnerabilities:
                amount *= 2
            hp = max(0, hp - amount)
            if not hp:
                break
    return record.model_copy(update={'hp': hp, 'last_tick_round': now_round,
                                     'burning': record.burning and hp > 0})


def extinguish_burning_object(record: BurningObject, *, method: Literal['doused', 'submerged', 'suffocated']) -> BurningObject:
    """Burning p177; caller verifies the actual medium/action, not a free intent."""
    if method not in ('doused', 'submerged', 'suffocated'):
        raise ValueError('The object requires an actual way to extinguish its fire.')
    return record.model_copy(update={'burning': False})


def _ordinary_authored_fireball_context(game):
    """Prove an existing flat authored arena, never infer missing measured custody.

    Fireball p131 / Cover p15, rules/SRD_CC_v5.2.pdf. Botanical context is also
    installed by the ordinary v6 arena builder; it is not a measured-scene grant.
    """
    context=getattr(game,'botanical_context',None)
    if context is None:
        if getattr(game,'_botanical_scene_owner',None) is not None:
            raise ValueError('Fireball requires measured area geometry here.')
        return None
    from adventure.botanical_geometry import BotanicalArenaContext,stand_height
    from adventure.botanical_scene_declarations import _extra_model_storage
    from adventure.candidate_v6 import Candidate,Encounter,ArenaGeometry
    from adventure.composition_current import Program
    from adventure.district_state import State
    from game_monster_web import _WebContext
    # Respect the existing Work-preserving optional-replay scope as well as
    # its committed binding; a copied Game context is not that scoped owner.
    binding=game._native_web_context()
    if (type(context) is not BotanicalArenaContext or type(binding) is not _WebContext
            or not isinstance(binding.program,Program) or not isinstance(binding.state,State)
            or getattr(game,'_botanical_scene_owner',None) is not None):
        raise ValueError('Fireball requires an actual flat authored arena.')
    program,state=binding.program,binding.state
    encounters=[row for row in program.encounters if row.id==context.encounter_id]
    own=program.owner.get(context.encounter_id)
    packages=[row for row in program.packages if row.id==own]
    if (len(encounters)!=1 or len(packages)!=1 or not isinstance(packages[0].ir,Candidate)
            or _extra_model_storage(packages[0].ir)):
        raise ValueError('Fireball requires its actual authored encounter source.')
    encounter,source=encounters[0],packages[0].ir
    if (not isinstance(encounter,Encounter) or type(context.geometry) is not ArenaGeometry
            or state.package_id!=program.id or state.mode!='combat'
            or state.active_encounter!=encounter.id or binding.encounter!=encounter.id
            or game.arena_encounter_id!=encounter.id or context.location!=state.location
            or state.encounters.get(encounter.id)!='unresolved'
            or state.location not in {encounter.location,*encounter.noise_locations}
            or program.owner.get(state.location)!=own
            or [row for row in source.encounters if row.id==encounter.id]!=[encounter]
            or [row for row in source.locations if row.id==state.location]
                !=[row for row in program.locations if row.id==state.location]
            or context.geometry!=encounter.geometry
            or (game.grid.width,game.grid.height)!=(encounter.width,encounter.height)):
        raise ValueError('Fireball requires matching actual authored arena geometry.')
    # Both source and composed tables matter: stripping a runtime owner or a
    # flattened declaration cannot turn a measured scene into an ordinary one.
    if (any(row.location==state.location for row in getattr(source,'measured_scenes',()))
            or any(row.location==state.location for row in program.measured_scenes)
            or any(row.location==state.location for row in getattr(source,'object_placements',()))
            or any(row.location==state.location for row in program.object_placements)
            or state.location in state.scene_positions or state.location in state.native_scene_receipts
            or getattr(game,'_botanical_object_supports',None)):
        raise ValueError('Fireball requires measured area geometry here.')
    geometry=context.geometry
    heights=tuple(sorted((row.x,row.y,row.height_feet) for row in geometry.surfaces))
    surfaces={(row.x,row.y) for row in geometry.surfaces}
    blocked={(row.x,row.y) for row in geometry.blocked_cells}
    if (geometry.ceiling_feet is not None or geometry.climb_links
            or len(surfaces)!=len(geometry.surfaces) or len(blocked)!=len(geometry.blocked_cells)
            or surfaces&blocked
            or surfaces|blocked!={(x,y) for x in range(encounter.width) for y in range(encounter.height)}
            or game.grid.heights!=heights or any(row.height_feet for row in geometry.surfaces)
            or any(unit.position.z or unit.flight_altitude_feet or unit.movement_mode!='ground'
                or getattr(unit,'measured_placement',None) is not None for unit in game.units.values())):
        raise ValueError('Fireball requires measured area geometry here.')
    for unit in game.units.values():
        stand_height(geometry,unit)
    return context


class C5FireballMixin:
    def _fireball_grid_guard(self, aim: FireballPoint | None = None):
        measured_guard = getattr(self, '_measured_fireball_grid_guard', None)
        if measured_guard is not None and measured_guard(aim):
            return
        context=_ordinary_authored_fireball_context(self)
        if (self.grid.heights and context is None
                or any(unit.position.z or unit.flight_altitude_feet or unit.movement_mode != 'ground'
                       for unit in self.units.values())
                or aim is not None and aim.height_feet):
            raise ValueError('Fireball requires measured area geometry here.')

    def _fireball_grid_aims(self, caster: Unit, ability):
        measured_aims = getattr(self, '_measured_fireball_grid_aims', None)
        if measured_aims is not None:
            handled = measured_aims(caster, ability)
            if handled is not None:
                return handled
        from los import has_los, occluder_cells
        self._fireball_grid_guard()
        blockers = occluder_cells(self.units.values(), caster.id, '')
        if self.botanical_context is not None:
            blockers|={(row.x,row.y) for row in self.botanical_context.geometry.blocked_cells}
        return [Vec2(x=x, y=y) for x in range(self.grid.width)
                for y in range(self.grid.height) if (x, y) not in blockers
                and any(math.hypot(x-cx, y-cy)*5 <= ability.range_feet + 1e-9
                    and ((cx, cy) == (x, y) or has_los((cx, cy), (x, y), blockers))
                    for cx, cy in caster.occupied_cells())]

    def _fireball_volume(self, caster: Unit, ability, aim: FireballPoint) -> FireballVolume:
        """Ordinary-grid reference; Root replaces this seam for measured arenas.

        Sphere p188 / Areas of Effect p176. The pinned Fireball p131 has no
        around-corners exception. Existing 5-foot grid distance/sampling applies.
        """
        measured_volume = getattr(self, '_measured_fireball_volume', None)
        if measured_volume is not None:
            handled = measured_volume(caster, ability, aim)
            if handled is not None:
                return handled
        from los import cover_between, has_los, occluder_cells
        self._fireball_grid_guard(aim)
        if Vec2(x=aim.x, y=aim.y) not in self._fireball_grid_aims(caster, ability):
            raise ValueError('Choose a point in range with a clear path.')
        origin = (aim.x, aim.y)
        blockers = occluder_cells(self.units.values(), '', '')
        walls=({(row.x,row.y) for row in self.botanical_context.geometry.blocked_cells}
               if self.botanical_context is not None else set())
        blockers|=walls
        cells = tuple(FireballPoint(x=x, y=y) for x in range(self.grid.width)
            for y in range(self.grid.height) if math.hypot(x-aim.x, y-aim.y) <= 4 + 1e-9
            and (origin == (x, y) or has_los(origin, (x, y), blockers - {(x, y)})))
        projected = {(point.x, point.y) for point in cells}
        # A copied Unit is only the native cover geometry's point-origin view.
        # Its identity differs from every real unit, including a harmed caster.
        source_id = '__fireball_origin__'
        while source_id in self.units:
            source_id = '_' + source_id
        point_source = caster.model_copy(update={'id': source_id,
            'position': caster.position.model_copy(update={'x': aim.x, 'y': aim.y}),
            'footprint_w': 1, 'footprint_h': 1,
            'terrain_cover':{**caster.terrain_cover,**{f'{x},{y}':'total' for x,y in walls}}})
        creatures, objects = [], []
        from game_authored_object_attack import AuthoredObjectUnit, MonsterWebObject
        from adventure.botanical_object_burning import fireball_burning_candidates
        owner = self._object_owner() if hasattr(self, '_authored_object_owner') else None
        source_objects = (set(fireball_burning_candidates(self, owner.program, owner.burning_work))
                          if owner is not None else set())
        for target in sorted(self.units.values(), key=lambda unit: unit.id):
            if target.dead or not projected.intersection(target.occupied_cells()):
                continue
            cover = cover_between(point_source, target, self.units.values())
            if cover == 'total':
                continue
            if target.controller == 'scenery':
                if (target.id in source_objects or not isinstance(target, (AuthoredObjectUnit, MonsterWebObject))
                        and target.object_flammable and not target.object_burning and target.hp > 0):
                    objects.append(target.id)
            else:
                creatures.append(FireballCreature(unit_id=target.id,
                    cover_bonus={'none': 0, 'half': 2, 'three_quarters': 5}[cover]))
        webs = tuple(FireballWebContact(source_id=owner.id, area_id=area.id,
                    point=FireballPoint(x=tile.x, y=tile.y))
                for owner, area in self._web_areas() for tile in area.tiles
                if (tile.x, tile.y) in projected
                and f'{tile.x},{tile.y}' not in area.burning_tiles)
        return FireballVolume(geometry='ordinary_grid', aim=aim, cells=cells,
            creatures=tuple(creatures), object_ids=tuple(objects), web_contacts=webs)

    def _fireball_validate_volume(self, volume: FireballVolume):
        if not isinstance(volume, FireballVolume):
            raise ValueError('Fireball requires a validated actual volume.')
        if any(not self.grid.in_bounds(point.x, point.y) for point in volume.cells):
            raise ValueError('Fireball volume lies outside the actual arena.')
        for hit in volume.creatures:
            unit = self.units.get(hit.unit_id)
            if unit is None or unit.dead or unit.controller == 'scenery':
                raise ValueError('A creature in the Fireball area is no longer available.')
        from game_authored_object_attack import AuthoredObjectUnit, MonsterWebObject
        from adventure.botanical_object_burning import fireball_burning_candidates
        owner = self._object_owner() if hasattr(self, '_authored_object_owner') else None
        source_objects = (set(fireball_burning_candidates(self, owner.program, owner.burning_work))
                          if owner is not None else set())
        for key in volume.object_ids:
            unit = self.units.get(key)
            if isinstance(unit, AuthoredObjectUnit):
                if key not in source_objects:
                    raise ValueError('Fireball source-owned object is no longer available.')
                continue
            if isinstance(unit, MonsterWebObject):
                raise ValueError('Native Web is not a flammable authored object.')
            if (unit is None or unit.controller != 'scenery' or unit.dead
                    or unit.hp <= 0 or not unit.object_flammable or unit.object_burning):
                raise ValueError('A flammable object in the Fireball area is no longer available.')
        if volume.geometry == 'measured' and volume.web_contacts:
            checker = getattr(self, '_fireball_live_web_contact', None)
            if checker is None or any(not checker(hit) for hit in volume.web_contacts):
                raise ValueError('Fireball requires actual measured Web contact.')

    def _adjust_c5_fireball_ability_enablement(self, caster, ability, units, result):
        if ability.id != 'fireball' or not result[0]:
            return result
        try:
            self._fireball_grid_guard()
        except ValueError as failure:
            # Root's measured adapter overrides this admission alongside aim
            # projection; a 2D fallback cannot silently certify measured play.
            return False, str(failure), result[2]
        return result

    def _c5_fireball_area_aim_tiles(self, caster, ability):
        if ability.id == 'fireball':
            return self._fireball_grid_aims(caster, self._effective_ability(caster, ability))
        return None

    def _c5_fireball_area_shape(self, caster, ability, aim):
        if ability.id == 'fireball':
            volume = self._fireball_volume(caster, ability, FireballPoint(x=aim.x, y=aim.y))
            return [Vec2(x=point.x, y=point.y) for point in volume.cells]
        return None

    def _c5_fireball_area_occupants(self, caster, ability, aim):
        if ability.id == 'fireball':
            volume = self._fireball_volume(caster, ability, FireballPoint(x=aim.x, y=aim.y))
            return [self.units[key] for key in
                [*(hit.unit_id for hit in volume.creatures), *volume.object_ids]]
        return None

    def _cast_fireball_area(self, caster, ability, action):
        normalize = getattr(self, '_normalize_measured_fireball_action', None)
        if normalize is not None:
            action = normalize(action)
        if (action.target_id is not None or action.target_ids is not None
                or action.effect_color is not None or action.condition is not None
                or action.skill is not None):
            raise ValueError('Fireball affects every creature in its area; choose only a point.')
        if action.target is not None:
            aim = FireballPoint(x=action.target.x, y=action.target.y,
                height_feet=getattr(action, 'target_height_feet', 0) or 0)
        else:
            aim = getattr(self, '_fireball_aim', None)
        if aim is None or action.target is None and self.armed_action_id != 'fireball':
            raise ValueError('Choose a point for Fireball first.')
        volume = self._fireball_volume(caster, ability, aim)
        self._fireball_validate_volume(volume)
        if not action.confirm:
            self._fireball_aim = aim
            self.armed_action_id = 'fireball'
            self.status_aim = Vec2(x=aim.x, y=aim.y)
            self.selected_target_ids = [hit.unit_id for hit in volume.creatures]
            return self.to_state()
        return self._resolve_fireball(caster, ability, volume)

    def _resolve_fireball(self, caster, ability, volume):
        wrap = getattr(self, '_wrap_measured_resolve_fireball', None)
        if wrap is not None:
            return wrap(
                caster,
                ability,
                volume,
                lambda resolved_volume: self._resolve_fireball_core(
                    caster, ability, resolved_volume
                ),
            )
        return self._resolve_fireball_core(caster, ability, volume)

    def _resolve_fireball_core(self, caster, ability, volume):
        # Recompute live membership even for an internal caller, never trust an
        # old preview or durable packet. Optional decisions replay this same cast.
        volume = self._fireball_volume(caster, ability, volume.aim)
        self._fireball_validate_volume(volume)
        if ability.resource and ability.resource.startswith('block:') and ability.paid_slot_level == 0:
            count = fireball_dice(max(3, ability.slot_level))
        else:
            context = slot_context(ability)
            count = fireball_dice(context.effective_rank)
        targets = [self.units[hit.unit_id] for hit in volume.creatures]
        if any(charmed_by(caster, target) for target in targets):
            raise ValueError('Charmed creatures cannot harm their charmer.')
        from srd.metamagic import ELEMENTS, begin
        possible_types = ELEMENTS if ability.metamagic == 'transmuted' else ('fire',)
        if not (volume.object_ids or volume.web_contacts or any(
                damage_after_traits(target, 100, kind) for target in targets for kind in possible_types)):
            raise ValueError('Fireball cannot affect a creature or flammable object in that area.')
        begin(self, caster, ability, targets=targets, damage_type='fire')
        meta = caster.metamagic_cast
        kind = meta.get('damage_type', 'fire')
        careful = set(meta.get('targets', ())) if meta.get('modifier') == 'careful' else set()
        if not (volume.object_ids or kind == 'fire' and volume.web_contacts or any(
                target.id not in careful and damage_after_traits(target, 100, kind)
                for target in targets)):
            raise ValueError('Fireball cannot affect a creature or flammable object in that area.')
        self._spend_cast(caster, ability)
        dice = Dice(self.rng)
        oc_faces = self._tier4_apply_overchannel(caster, ability, dice, dice_count=count, die_sides=6) if hasattr(self, '_tier4_apply_overchannel') else None
        faces = oc_faces if oc_faces is not None else self._maybe_empower(caster, dice.roll_faces(count, 6), 6)
        total = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        from models import CombatTargetResult
        dc = unit_spell_save_dc(caster, ability.id)
        per_target_results: list[CombatTargetResult] = []
        for hit, target in zip(volume.creatures, targets):
            save = resolve_save(dice, target=target, source=caster, units=self.units.values(),
                ability='DEX', score=target.dexterity, dc=dc, ignore_cover=True,
                extra=hit.cover_bonus + (dice.roll(1, 4) if 'blessed' in target.conditions
                    and target.id not in careful else 0))
            self._push_log('save', actor=target.name,
                text=f'{target.name}: Dexterity save {save.total} vs {dc} — '
                     f'{"success" if save.success else "failure"}.',
                save_ability='DEX', save_dc=dc, save_success=save.success)
            # Shared _hurt's flat target-Web ignition must not leak into a
            # measured area. Ignite only the validated contact set below.
            self._fireball_harm_depth = getattr(self, '_fireball_harm_depth', 0) + 1
            try:
                dealt = self._hurt(target, total//2 if save.success else total, dice,
                    damage_type=kind, source=caster, spell=ability.id)
            finally:
                self._fireball_harm_depth -= 1
            per_target_results.append(
                CombatTargetResult(
                    unit_id=target.id,
                    damage=dealt,
                    damage_type=kind,
                    outcome='hit' if dealt > 0 else 'miss',
                    save_success=save.success,
                    downed=target.hp <= 0,
                )
            )
            self._push_log('damage', actor=caster.name, target=target.name,
                text=f'Fireball deals {dealt} {kind.title()} damage to {target.name}.',
                damage=dealt, damage_faces=list(faces), attack_name=ability.label)
        self._fireball_ignite_objects(volume, caster)
        if kind == 'fire':
            self._fireball_ignite_web_contacts(volume, caster)
        self._disarm()
        self._recompute_reachable(caster)
        from combat import facing_toward
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        aim = Vec2(x=volume.aim.x, y=volume.aim.y)
        self._queue_ability_playback(caster, targets[0] if targets else None,
            ability=ability, outcome='hit', damage=total, damage_type=kind,
            target_ids=[hit.unit_id for hit in volume.creatures],
            target_results=per_target_results, save_ability='DEX', save_dc=dc,
            projectile=ProjectileSpec(asset='fireball', origin=origin, target=aim,
                facing=facing_toward((origin.x, origin.y), (aim.x, aim.y)), miss_end=aim),
            impact=ImpactSpec(style='buff', asset='fireball', origin=origin, target=aim,
                tiles=[Vec2(x=point.x, y=point.y) for point in volume.cells]))
        return self.to_state()

    def _suppress_fireball_ignite_webs(self) -> bool:
        return bool(getattr(self, '_fireball_harm_depth', 0))

    def _fireball_ignite_objects(self, volume, caster):
        # Ground scenery is an actual unheld/unworn object; never enumerate a
        # hero's inventory or infer fuel/flammability from a kind or asset.
        # Root binds these exact identities to durable authored object state.
        from game_authored_object_attack import AuthoredObjectUnit
        from adventure.botanical_object_burning import ignite_fireball_objects
        own_ids = tuple(key for key in volume.object_ids if isinstance(self.units[key], AuthoredObjectUnit))
        if own_ids:
            owner = self._object_owner()
            ignite_fireball_objects(self, owner.program, owner.burning_work, own_ids)
        for key in volume.object_ids:
            target = self.units[key]
            if not isinstance(target, AuthoredObjectUnit):
                target.object_burning = True
            self._push_log('spell', actor=caster.name, target=target.name,
                text=f'Fireball ignites {target.name}.')

    def _fireball_ignite_web_contacts(self, volume, caster):
        # Web p174: real exposed cells burn for one round using their existing
        # 2d4/start-turn/cleanup consumer. They are not generic burning objects.
        areas = {(owner.id, area.id): area for owner, area in self._web_areas()}
        for hit in volume.web_contacts:
            area = areas.get((hit.source_id, hit.area_id))
            if area is None:  # The burst may already have ended its owner's source.
                continue
            point = hit.point
            if any((tile.x, tile.y) == (point.x, point.y) for tile in area.tiles):
                area.burning_tiles.setdefault(f'{point.x},{point.y}',
                    {'source': caster.id, 'side': caster.controller})
