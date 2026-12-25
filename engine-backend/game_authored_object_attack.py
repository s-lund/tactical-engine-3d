"""Object-attack preparation with real actions; shared registration is separate.

Rules Glossary Attack p177, Breaking Objects pp177-178, Unarmed Strike p190,
Savage Attacker p87, rules/SRD_CC_v5.2.pdf; see NOTICE. Root owns placement,
shared dispatch and measured scene admission.
"""
from __future__ import annotations

from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Literal, TYPE_CHECKING

import gear
from adventure.botanical_state import AuthoredObjectState
from combat import (attack_action_id, facing_toward, resolve_unit_attack, is_ranged,
    overshoot_tile, unseen_attack_flags, effective_ac)
from game_action_dispatch import DispatchResult
from game_damage import (
    apply_object_strike_damage,
    remove_dead_object,
    resolve_authored_object_hurt,
    settle_authored_object_damage,
)
from game_monster_web import MonsterWebObject, _projection as native_web_projection
from game_playback import PendingCombat
from game_targeting import object_strike_legal
from los import cover_bonus
from models import Unit, Vec2, Vec3, ProjectileSpec
from pydantic import BaseModel, ConfigDict, Field
from srd.dice import Dice, ability_modifier
from srd.attack import resolve_attack
from srd.champion import critical_threshold
from srd.equipment import WEAPONS
from srd.status import damage_after_traits, attack_flags

if TYPE_CHECKING:
    from adventure.composition_current import Program
    from adventure.district_state import State
    from adventure.district import Work


class AuthoredObjectUnit(Unit):
    """Disposable typed projection of the actual authored-object HP record."""
    kind: Literal['authored_object'] = 'authored_object'
    controller: Literal['scenery'] = 'scenery'
    creature_type: Literal['object'] = 'object'


class ObjectPlacement(BaseModel):
    """Root supplies the actual tactical origin and full footprint."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    position: Vec3
    footprint_w: int = Field(strict=True,ge=1,le=8)
    footprint_h: int = Field(strict=True,ge=1,le=8)


@dataclass(frozen=True)
class _ObjectOwner:
    program: Program
    state: State
    placements: dict[str, ObjectPlacement]
    burning_work: Work | None = None


_object_work = ContextVar('actual_authored_object_work', default=None)
_PROFILE = ('attack_name', 'attack_kind', 'attack_bonus', 'damage_dice',
    'damage_die', 'damage_modifier', 'damage_type', 'range_feet',
    'weapon_properties', 'equipped_weapon_id', 'carried_weapon_ids')


class BasicUnarmedProfile(BaseModel):
    """Printed Damage option, p190; no equipment or Unit profile mutation.

    This explicit profile seam is reusable by Root's general action admission.
    It does not grant Grapple/Shove or specialized natural/Monk attacks.
    """
    model_config = ConfigDict(extra='forbid', frozen=True)
    attack_bonus: int
    damage_modifier: int
    range_feet: Literal[5] = 5
    damage_type: Literal['bludgeoning'] = 'bludgeoning'
    attack_name: Literal['Unarmed Strike'] = 'Unarmed Strike'

    @classmethod
    def of(cls, actor: Unit):
        return cls(attack_bonus=ability_modifier(actor.strength)+actor.proficiency_bonus,
            damage_modifier=1+ability_modifier(actor.strength))


def resolve_basic_unarmed(actor, target, dice, units, profile, *, extra_bonus=0,
                          extra_disadvantage=False, botanical_context=None):
    """Actual common d20/optional-check primitives with a separate body profile.

    No weapon style, Magic Weapon/Sacred Weapon, mastery property, Savage Attacker or
    creature-only rider can enter this basic profile. Actual conditions, cover,
    Champion critical threshold and Bardic Inspiration remain real consumers.
    """
    from bard_checks import finish_attack
    advantage, disadvantage = attack_flags(actor,target,units,botanical_context=botanical_context)
    unseen_adv, unseen_dis = unseen_attack_flags(actor,target,units,botanical_context=botanical_context)
    threshold = critical_threshold(actor,'melee')
    result = resolve_attack(dice,attack_bonus=profile.attack_bonus,
        target_ac=effective_ac(target)+cover_bonus(actor,target,units,botanical_context=botanical_context),
        damage_dice=0,damage_die=1,damage_modifier=profile.damage_modifier,
        advantage=advantage or unseen_adv or actor.steady_aim,
        disadvantage=disadvantage or unseen_dis or extra_disadvantage
            or 'enfeebled_next' in actor.conditions,
        extra_bonus=extra_bonus,critical_threshold=threshold)
    result = finish_attack(dice,actor,result,damage_dice=0,damage_die=1,
        damage_modifier=profile.damage_modifier,critical_threshold=threshold)
    # Existing Sap applies to the next attack roll, including a body attack;
    # consuming its real mark is distinct from granting a weapon mastery rider.
    from srd.mastery import consume_attack_marks
    consume_attack_marks(actor,target)
    if target.id not in actor.attacked_this_turn:
        actor.attacked_this_turn.append(target.id)
    actor.steady_aim = False
    return result



class AuthoredObjectAttackMixin:
    """Install before actual GameSession; creature paths delegate unchanged."""

    def _object_measured_context(self):
        from game_authored_object_measured import uses_measured_objects
        if uses_measured_objects(self) or (getattr(self,'_monster_web_context',None) is not None
                and self._native_web_uses_measured_geometry()):
            return self.botanical_context
        return None

    def _validate_measured_objects(self):
        from game_authored_object_measured import uses_measured_objects, validate_measured_object_records
        if uses_measured_objects(self):
            validate_measured_object_records(self, allow_completed_projection=False)

    def _project_authored_object_state(self, proceed):
        from game_authored_object_measured import (uses_measured_objects,
            validate_measured_object_records, measured_object_view_scope)
        with measured_object_view_scope(self):
            if uses_measured_objects(self):
                validate_measured_object_records(self)
            return proceed()

    def _intercept_authored_object_action(self, action, proceed):
        """Scope authored-object state, burning RNG, and speculative rollback."""
        self._validate_measured_objects()
        owner = getattr(self, '_authored_object_owner', None)
        if owner is None:
            return DispatchResult.delegate()
        if owner.burning_work is not None:
            from adventure.botanical_object_burning import _actual_work, _action_rng
            work = owner.burning_work
            _actual_work(owner.program, work)
            if owner.state is not work.state or work.game is not self:
                raise ValueError('object_burning_apply_actual_work_required')
            _action_rng(self, work)
        baseline = deepcopy((owner.state.authored_objects, owner.state.containers))
        rng = self.rng
        token = _object_work.set((self, owner))
        try:
            result = proceed()
            if getattr(self, '_tactical_resume', None) is not None:
                owner.state.authored_objects, owner.state.containers = baseline
            return DispatchResult.handled(result)
        except Exception:
            owner.state.authored_objects, owner.state.containers = baseline
            raise
        finally:
            rng.setstate(self.rng.getstate())
            self.rng = rng
            self._authored_object_owner = owner
            _object_work.reset(token)

    def _rebind_burning_replay_rng(self):
        """Only actual optional replay entry may repair an equal-state RNG pointer.

        The captured owner survives the existing Game dictionary deep restore.
        A copied Work never becomes authority, and differing RNG state refuses.
        Read-only volume/outgoing-view validation never invokes this method.
        """
        owner = self._object_owner() if hasattr(self, '_authored_object_owner') else None
        if owner is None or owner.burning_work is None:
            return
        from adventure.botanical_object_burning import _actual_work
        work = owner.burning_work
        _actual_work(owner.program, work)
        if owner.state is not work.state or work.game is not self:
            raise ValueError('object_burning_replay_actual_work_required')
        if self.rng is not work.rng:
            if self.rng.getstate() != work.rng.getstate():
                raise ValueError('object_burning_replay_rng_state_mismatch')
            self.rng = work.rng

    def _object_owner(self):
        scoped = _object_work.get()
        return scoped[1] if scoped is not None and scoped[0] is self else self._authored_object_owner

    def bind_authored_objects(self, program: Program, state: State, placements: dict[str, ObjectPlacement]):
        from game_authored_object_measured import MeasuredObjectPlacement, bind_measured_authored_objects
        if type(placements) is dict and any(type(p) is MeasuredObjectPlacement for p in placements.values()):
            return bind_measured_authored_objects(self,program,state,placements)
        from adventure.composition_current import Program
        from adventure.district_state import State
        from game import GameSession
        if (not isinstance(self, GameSession) or not isinstance(program, Program)
                or not isinstance(state, State) or state.package_id != program.id
                or not set(state.party.units) <= self.units.keys()):
            raise ValueError('actual_object_game_program_state_required')
        rows = [row for row in program.authored_objects if row.location == state.location]
        if (type(placements) is not dict or set(placements) != {row.id for row in rows}
                or any(not isinstance(pos, ObjectPlacement) for pos in placements.values())):
            raise ValueError('explicit_actual_object_placements_required')
        if (any(height for _, _, height in self.grid.heights)
                or any(u.position.z or u.flight_altitude_feet for u in self.units.values())
                or any(pos.position.z for pos in placements.values())):
            raise ValueError('ordinary_grid_object_preparation_refuses_measured_geometry')
        owner = _ObjectOwner(program, state, deepcopy(placements))
        self._authored_object_owner = owner
        if not hasattr(self, '_object_noise'):
            self._object_noise = set()
        for row in rows:
            self._object_definition(row.id)
            retained = state.authored_objects.get(row.id)
            if not isinstance(retained, AuthoredObjectState):
                raise ValueError('actual_authored_object_hp_required')
            unit = self._object_projection(row.id)
            if any(not self.grid.in_bounds(x,y) for x,y in unit.occupied_cells()):
                raise ValueError('actual_object_placement_out_of_bounds')
            if row.id in self.units and not isinstance(self.units[row.id], AuthoredObjectUnit):
                raise ValueError('actual_object_identity_collision')
            if not unit.hp and row.id not in self.units:
                continue  # Never resurrect a settled destroyed projection.
            self.units[row.id] = unit

    def _object_definition(self, key):
        owner = self._object_owner()
        from game_botanical_scene_elapsed import native_timer_location
        location = native_timer_location(self,owner.state)
        row = next((r for r in owner.program.authored_objects if r.id == key), None)
        if (row is None or row.location != location
                or key not in owner.placements
                or owner.program.owner.get(key) is None
                or row.container not in owner.state.containers
                or row.noise_encounter not in owner.state.encounters):
            raise ValueError('actual_local_authored_object_required')
        return row

    def _object_projection(self, key):
        owner, row = self._object_owner(), self._object_definition(key)
        from game_authored_object_measured import MeasuredObjectPlacement, measured_object_projection
        if type(owner.placements[key]) is MeasuredObjectPlacement:
            return measured_object_projection(self,key,allow_completed_projection=False)
        hp = owner.state.authored_objects[key].hp
        placement = owner.placements[key]
        container = next(r for r in owner.program.containers if r.id==row.container)
        package_id = owner.program.owner[row.container]
        package = next(p for p in owner.program.packages if p.id==package_id)
        name = next(a.text for a in package.catalog.assets if a.id==container.name.text_id)
        return AuthoredObjectUnit(id=key, name=name, position=placement.position.model_copy(),
            footprint_w=placement.footprint_w,footprint_h=placement.footprint_h,
            hp=hp, hp_max=row.hp_max, armor_class=row.armor_class,
            damage_immunities=list(row.immunities), damage_vulnerabilities=[],
            object_damageable=True, object_burning=owner.state.authored_objects[key].burning is not None,
            cover_degree='none', speed_feet=0,
            movement_max=0, movement_remaining=0, action_available=False,
            bonus_available=False, reaction_available=False, damage_dice=0,
            damage_modifier=0, recoverable_gear=[])

    def _check_object_projection(self, target):
        from game_authored_object_measured import _projection_type, validate_measured_object_projection
        if type(target) is _projection_type():
            validate_measured_object_projection(self,target,allow_completed_projection=False)
            if target.hp <= 0:
                raise ValueError('actual_live_object_required')
            return
        if isinstance(target, AuthoredObjectUnit):
            expected = self._object_projection(target.id)
            fields = ('kind','controller','creature_type','position','footprint_w','footprint_h',
                'hp','hp_max','armor_class','damage_immunities','damage_vulnerabilities',
                'damage_resistances','object_damageable','object_magical','object_unsecured',
                'object_flammable','object_burning','conditions','status_sources')
            if any(getattr(target, f) != getattr(expected, f) for f in fields):
                raise ValueError('stale_authored_object_projection')
        elif isinstance(target, MonsterWebObject):
            row = self._native_web_row(target.id)  # Existing actual source/table binding.
            expected = self._native_web_projection(target.id,row)
            fields = ('kind','controller','creature_type','position','footprint_w','footprint_h',
                'hp','hp_max','armor_class','damage_immunities','damage_vulnerabilities',
                'damage_resistances','object_damageable')
            if any(getattr(target,f) != getattr(expected,f) for f in fields):
                raise ValueError('stale_native_web_attack_projection')
        else:
            raise ValueError('actual_owned_breakable_object_required')
        if self.units.get(target.id) is not target or target.hp <= 0:
            raise ValueError('actual_live_object_required')

    def _held_object_profile(self, actor, target, *, unarmed=False):
        owner = (self._native_web_context() if isinstance(target, MonsterWebObject)
                 else self._object_owner())
        record = owner.state.party.records.get(actor.id)
        if record is None or actor.wild_shape_backup:
            raise ValueError('actual_held_weapon_required')
        gear.validate(record)
        expected = actor.model_copy(deep=True)
        gear.apply_stats(record, expected, record)
        if any(getattr(actor, f) != getattr(expected, f) for f in _PROFILE):
            raise ValueError('stale_actual_held_profile')
        weapon = WEAPONS.get(actor.equipped_weapon_id)
        if unarmed:
            if not isinstance(target,MonsterWebObject):
                raise ValueError('cabinet_suitable_held_melee_weapon_required')
            if any(e.get('spell')=='alter_self' for e in actor.status_sources):
                raise ValueError('specialized_unarmed_profile_requires_released_hook')
            return BasicUnarmedProfile.of(actor)
        if actor.dropped_weapon:
            raise ValueError('actual_held_weapon_required')
        if isinstance(target, AuthoredObjectUnit) and (weapon is None or weapon.attack_kind != 'melee'):
            raise ValueError('cabinet_suitable_held_melee_weapon_required')
        if weapon is None:
            raise ValueError('actual_held_weapon_required')
        return actor

    def _object_strike_legal(self, actor, target, *, unarmed=False):
        return object_strike_legal(self, actor, target, unarmed=unarmed)

    def _intercept_authored_object_attack(self, unit_id, target_id, attack_id=None):
        target = self.units.get(target_id)
        if not isinstance(target, (AuthoredObjectUnit, MonsterWebObject)):
            return None
        self._require_player_turn()
        self._require_no_pending()
        actor = self.units.get(unit_id)
        unarmed = attack_id == 'unarmed_strike'
        if actor is None or attack_id not in (None,attack_action_id(actor.attack_name),'unarmed_strike'):
            raise ValueError('actual_selected_held_attack_required')
        profile = object_strike_legal(self,actor,target,unarmed=unarmed)
        event = self._resolve_object_strike(actor,target,profile)
        if isinstance(target, AuthoredObjectUnit):
            # Actual strike, including miss. No noise before real resolution.
            self._object_noise.add(self._object_definition(target.id).noise_encounter)
        self._enqueue(event)
        self._reachable = {}
        return self.to_state()

    def _resolve_object_strike(self, actor, target, profile):
        if actor.class_kit == 'barbarian':
            from srd.barbarian import record_attack_roll
            record_attack_roll(actor,reckless=False,own_turn=self._is_own_turn(actor),enemy=False)
        dice = Dice(self.rng)
        bless = dice.roll(1,4) if 'blessed' in actor.conditions else 0
        mockery = 'vicious_mockery' in actor.conditions
        dark = set(target.occupied_cells()).issubset(actor.unlit_cells)
        unarmed = isinstance(profile,BasicUnarmedProfile)
        resolver = resolve_basic_unarmed if unarmed else resolve_unit_attack
        args = (profile,) if unarmed else ()
        result = resolver(actor,target,dice,self.units.values(),*args,
            extra_bonus=bless, extra_disadvantage=mockery or dark,botanical_context=self._object_measured_context())
        self._end_hide_if_any(actor,'attack roll')
        if mockery:
            actor.conditions = [c for c in actor.conditions if c != 'vicious_mockery']
        if result.outcome == 'hit':
            result = apply_object_strike_damage(
                actor,
                target,
                dice,
                result,
                damage_type=profile.damage_type,
                unarmed=unarmed,
                apply_savage_attacker_fn=self._apply_savage_attacker,
                cut_damage_roll_fn=self._cut_damage_roll,
                hurt_fn=self._hurt,
            )
        actor.conditions = [c for c in actor.conditions if c != 'enfeebled_next']
        self._consume_attack_strike(actor)
        origin, dest = (actor.position.x,actor.position.y),(target.position.x,target.position.y)
        actor.facing = facing_toward(origin,dest)
        self._log_resolved_attack(actor,target,result_d20=result.d20,
            d20_other=result.d20_other,attack_bonus=result.d20_total-result.d20-bless,
            d20_total=result.d20_total,target_ac=result.target_ac,hit=result.outcome=='hit',
            advantage=result.advantage,disadvantage=result.disadvantage,
            disadvantage_reason=None,critical=result.critical,
            damage_faces=list(result.damage_faces),weapon_damage=result.damage,
            sneak_check=None,sneak_faces=[],sneak_extra=0,extra_bonus=bless,
            damage_type=profile.damage_type if result.outcome=='hit' else None)
        ranged = not unarmed and is_ranged(actor)
        projectile = None
        if ranged:
            mx,my = overshoot_tile(origin,dest)
            from models import weapon_projectile_asset
            projectile = ProjectileSpec(style=actor.projectile_style or 'orb',
                asset=weapon_projectile_asset(actor),origin=Vec2(x=origin[0],y=origin[1]),
                target=Vec2(x=dest[0],y=dest[1]),facing=actor.facing,miss_end=Vec2(x=mx,y=my))
        return PendingCombat(id=self._next_playback_id(),attacker_id=actor.id,
            defender_id=target.id,attacker_facing=actor.facing,
            defender_facing=target.facing,outcome=result.outcome,damage=result.damage,
            resolved=True,delivery='projectile' if ranged else 'melee',projectile=projectile,
            d20=result.d20,d20_total=result.d20_total,
            target_ac=result.target_ac,disadvantage=result.disadvantage,
            advantage=result.advantage,critical=result.critical,attack_name=profile.attack_name)

    def _remove_dead_authored_object(self, unit_id):
        # Breaking Objects p178: HP0 destruction is already owned by the actual
        # object's record. Do not run creature death saves/downed/condition work.
        target = self.units.get(unit_id)
        if isinstance(target,(AuthoredObjectUnit,MonsterWebObject)):
            if target.hp == 0:
                hp = (self._object_owner().state.authored_objects[unit_id].hp
                    if isinstance(target,AuthoredObjectUnit) else self._native_web_row(unit_id).hp)
                remove_dead_object(self.units, unit_id, expected_hp=hp)
            return True
        return False

    def _intercept_authored_object_hurt(self, unit, amount, dice, *, damage_type='', source=None, critical=False,
              components=None, maximum=None, spell=None, preserve_turn=False, encounter_context=None):
        del dice, source, critical, spell, preserve_turn, encounter_context
        if not isinstance(unit, AuthoredObjectUnit):
            return None
        return resolve_authored_object_hurt(
            unit,
            amount,
            damage_type=damage_type,
            components=components,
            maximum=maximum,
            check_projection=self._check_object_projection,
            get_owner=self._object_owner,
            has_support_loss=lambda object_id: any(
                record.support.object_id == object_id
                for record in getattr(self, '_botanical_object_supports', {}).values()
            ),
            on_support_loss=self._settle_object_support_loss,
        )
