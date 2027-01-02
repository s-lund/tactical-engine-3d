"""Level 2 feature and spell resolvers. rules/SRD_CC_v5.2.pdf.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from typing import TYPE_CHECKING

from combat import overshoot_tile, chebyshev_distance, facing_toward, is_ranged, resolve_unit_attack
from los import has_los, occluder_cells
from models import DecisionOption, Facing, ImpactSpec, ProjectileSpec, Unit, Vec2, Vec3
from srd.abilities import (
    FONT_FULL_REASON,
    FONT_NO_SLOT_REASON,
    FONT_POINTS_REASON,
    NO_CONDITION_REASON,
    NO_WEAPON_HIT_REASON,
    ability_has_ranged_disadvantage,
    spellcasting_modifier,
    unit_spell_attack_bonus,
    unit_spell_save_dc,
)
from srd.dice import Dice, ability_modifier
from srd.saves import resolve_save
from srd.sheets import range_squares, squares_from_speed
from srd.wild_shape import Form, known_forms

if TYPE_CHECKING:
    from game import GameState

_WILD_SHAPE_RESTORE_FIELDS = (
    "kind", "portrait", "size", "creature_type", "strength", "dexterity", "constitution", "armor_class",
    "melee_defense", "speed_feet", "movement_max", "darkvision_feet", "senses", "attack_name",
    "attack_kind", "attack_bonus", "melee_attack", "melee_damage", "damage_dice", "damage_die",
    "damage_modifier", "damage_type", "range_feet", "armor_category", "free_hands",
    "weapon_properties", "equipped_weapon_id", "projectile_asset", "projectile_style",
    "offhand_profile", "dropped_weapon", "damage_resistances", "damage_immunities",
    "damage_vulnerabilities", "condition_immunities", "save_advantages", "sleeps",
)

CURABLE = frozenset({"blinded", "deafened", "paralyzed", "poisoned"})


class L2AbilityMixin:
    @staticmethod
    def _l2_effective_rank(ability):
        """Named L2 higher-slot rules; actual paid/effective definition is shared."""
        rank = ability.slot_level
        if type(rank) is not int or rank < 2:
            raise ValueError("This level-2 spell requires an effective rank of at least 2.")
        return rank

    @staticmethod
    def _l2_source_rank(caster, spell):
        # Explicit old L2 effects lack rank metadata; their original base is 2.
        # New effects retain rank on the exact source, not current slots/casts.
        rank = caster.spell_modifiers.get(spell, {}).get("effective_rank", 2)
        if type(rank) is not int or rank < 2:
            raise ValueError("The retained spell has an invalid effective rank.")
        return rank

    @staticmethod
    def _l2_retain_rank(caster, spell, rank):
        data = dict(caster.spell_modifiers.get(spell, {}))
        data["effective_rank"] = rank
        caster.spell_modifiers[spell] = data

    def _misty_tiles(self, caster: Unit) -> list[Vec2]:
        occupied = self._occupied(except_unit_id=caster.id)
        origin = (caster.position.x, caster.position.y)
        occluders = occluder_cells(self.units.values(), caster.id, "")
        reach = range_squares(30)
        tiles: list[Vec2] = []
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                dest = (x, y)
                if dest == origin or dest in occupied:
                    continue
                if chebyshev_distance(origin, dest) > reach:
                    continue
                if not has_los(origin, dest, occluders):
                    continue
                tiles.append(Vec2(x=x, y=y))
        tiles.sort(key=lambda tile: (tile.x, tile.y))
        return tiles

    def _maybe_empower(self, caster: Unit, faces: list[int], die: int) -> list[int]:
        from srd.metamagic import empower
        if caster.metamagic_choices:
            return empower(caster, faces, die, Dice(self.rng))
        if "empowered" not in caster.conditions:
            return faces
        dice = Dice(self.rng)
        cap = max(1, ability_modifier(caster.charisma))
        out = list(faces)
        rerolls = 0
        for i, face in enumerate(out):
            if rerolls >= cap:
                break
            if face <= 2:
                out[i] = dice.roll(1, die)
                rerolls += 1
        caster.conditions = [item for item in caster.conditions if item != "empowered"]
        return out

    def _resolve_l2_ability(self, caster: Unit, ability, targets: list[Unit]):
        from game_ability_dispatch import dispatch_l2_ability

        return dispatch_l2_ability(self, caster, ability, targets)

    def _queue_self_sound(self, caster: Unit, ability, text: str) -> None:
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._push_log("spell", actor=caster.name, text=text, attack_name=ability.label)
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="sound",
                asset=ability.icon or ability.id,
                origin=origin,
                target=origin,
            ),
        )

    def _resolve_misty_step(
        self, caster: Unit, ability, tile: Vec2 | None
    ) -> GameState:
        if tile is None:
            raise ValueError("Choose an unoccupied space you can see.")
        legal = {(item.x, item.y) for item in self._misty_tiles(caster)}
        dest = (tile.x, tile.y)
        if dest not in legal:
            raise ValueError("Cannot teleport there")
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        from game_spells_l7_l9 import check_teleport_blocked
        tp_blocked = check_teleport_blocked(self, caster, dest)
        if tp_blocked:
            self._push_log("spell", actor=caster.name, attack_name=ability.label, text=tp_blocked)
            return self.to_state()
        previous_cells=set(caster.occupied_cells())
        caster.position = Vec3(x=tile.x, y=tile.y, z=caster.position.z)
        self._web_enter(caster,previous_cells)
        self._sync_warding_bonds()
        self._sync_silence_units()
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id == "moonbeam":
                    area_cells = {(t.x, t.y) for t in area.tiles}
                    if set(caster.occupied_cells()).intersection(area_cells) and not previous_cells.intersection(area_cells):
                        self._trigger_moonbeam(source, area, caster)
        origin = Vec2(x=tile.x, y=tile.y)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} teleports with {ability.label}.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="misty_step",
                origin=origin,
                target=origin,
            ),
        )
        return self.to_state()

    def _resolve_scorching_ray(self, caster, ability, target):
        # Scorching Ray p159, rules/SRD_CC_v5.2.pdf: 3 rays (+1 per slot above 2),
        # hurled at one target within range or at several.
        rays = 3 + self._l2_effective_rank(ability) - 2
        targets = target if isinstance(target, list) else [target]
        if not targets:
            raise ValueError("Choose at least one creature.")
        if len(targets) > rays:
            raise ValueError(f"Scorching Ray can target at most {rays} creatures.")
        queue = [targets[i % len(targets)] for i in range(rays)]
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        return self._scorching_ray_next(caster=caster, ability=ability, queue=queue)

    def _scorching_ray_next(self, *, caster, ability, queue=None, target=None, remaining=0, result=None):
        if queue is None:
            queue = [target] * remaining if target is not None else []
        while queue and queue[0].hp <= 0:
            queue = queue[1:]
        if not queue:
            return self.to_state()
        current, rest = queue[0], queue[1:]
        return self._resolve_spell_attack(caster, ability, current, damage_dice=2, damage_die=6,
            damage_type='fire', damage_modifier=0, spend=False,
            after=('_scorching_ray_next', dict(caster=caster, ability=ability, queue=rest)))

    def _resolve_acid_arrow(self, caster: Unit, ability, target: Unit) -> GameState:
        # Acid Arrow p107: both initial and later dice use this original rank.
        rank = self._l2_effective_rank(ability)
        damage_dice = 4 + rank - 2
        origin = (caster.position.x, caster.position.y)
        dest = (target.position.x, target.position.y)
        dice = Dice(self.rng)
        result = resolve_unit_attack(
            caster,
            target,
            dice,
            self.units.values(),
            extra_disadvantage=ability_has_ranged_disadvantage(
                caster, ability, self.units.values()
            , botanical_context=self.botanical_context),
            attack_kind="ranged_spell",
            attack_bonus=unit_spell_attack_bonus(caster),
            damage_dice=damage_dice,
            damage_die=4,
            damage_modifier=0,
         botanical_context=self.botanical_context)
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        return self._shield_attack(target, result, '_finish_acid_arrow', {'ability': ability, 'caster': caster, 'dest': dest, 'dice': dice, 'origin': origin, 'result': result, 'target': target, 'damage_dice': damage_dice, 'damage_die': 4, 'damage_modifier': 0, 'effective_rank': rank})

    def _finish_acid_arrow(self, *, ability, caster, dest, dice, origin, result, target, damage_dice, damage_die, damage_modifier, effective_rank, c5_damage_ready=False, damage_type='acid', retained_modifiers=None, half=False):
        hit = result.outcome == "hit"
        dice_faces = list(result.damage_faces)
        if hit:
            # Uncanny Dodge and Acid Arrow, rules/SRD_CC_v5.2.pdf:
            # retain the completed initial hit, including optional rerolls and
            # its type. The independent end-of-turn damage is not halved.
            if not c5_damage_ready:
                oc_faces = (
                    self._tier4_apply_overchannel(
                        caster, ability, dice,
                        dice_count=len(dice_faces),
                        die_sides=4,
                        slot_level=effective_rank,
                    )
                    if hasattr(self, "_tier4_apply_overchannel")
                    else None
                )
                faces = oc_faces if oc_faces is not None else self._maybe_empower(caster, dice_faces, 4)
                io_bonus = 0
                if result.d20 == 20:
                    from srd.epic_boons import irresistible_offense_nat20_bonus
                    io_bonus = irresistible_offense_nat20_bonus(caster)
                retained_modifiers = dict(caster.metamagic_cast, effective_rank=effective_rank)
                damage_type = caster.spell_modifiers.get(ability.id, {}).get('damage_type', 'acid')
                result = replace(result, damage=self._cut_damage_roll(caster, dice, sum(faces) + io_bonus, ability.label), damage_faces=tuple(faces))
                if io_bonus > 0:
                    self._push_log(
                        "damage",
                        actor=caster.name,
                        target=target.name,
                        damage=io_bonus,
                        attack_name="Overwhelming Strike",
                        text=f"{caster.name}'s Overwhelming Strike (natural 20) adds +{io_bonus} extra {damage_type} damage!",
                    )
                if self._offer_uncanny_dodge(target, attacker=caster, result=result,
                    components=[(result.damage, damage_type)], continuation='_finish_acid_arrow',
                    context={'ability': ability, 'caster': caster, 'dest': dest, 'dice': dice, 'origin': origin, 'result': result, 'target': target, 'damage_dice': damage_dice, 'damage_die': damage_die, 'damage_modifier': damage_modifier, 'effective_rank': effective_rank, 'c5_damage_ready': True, 'damage_type': damage_type, 'retained_modifiers': retained_modifiers}):
                    return self.to_state()
            from game_c5_rogue import attack_components
            damage = result.damage
            self._hurt(target, damage, dice, damage_type=damage_type, source=caster, spell=ability.id,
                critical=result.critical, components=attack_components([(damage, damage_type)], half=half))
            self._set_timed(target, "acid_arrow", 1, source=caster.id)
            target.timed_spell_modifiers['acid_arrow'] = retained_modifiers
        else:
            oc_faces = (
                self._tier4_apply_overchannel(
                    caster, ability, dice,
                    dice_count=damage_dice,
                    die_sides=4,
                    slot_level=effective_rank,
                )
                if hasattr(self, "_tier4_apply_overchannel")
                else None
            )
            initial = oc_faces if oc_faces is not None else self._maybe_empower(caster, dice.roll_faces(damage_dice, 4), 4)
            damage = self._cut_damage_roll(caster, dice, sum(initial), ability.label) // 2
            self._hurt(target, damage, dice, damage_type='acid', source=caster, spell=ability.id)
        from combat import overshoot_tile

        miss_x, miss_y = overshoot_tile(origin, dest)
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit" if hit else "miss",
            damage=damage,
            projectile=ProjectileSpec(
                style="orb",
                asset=ability.projectile_asset or "mage_bolt",
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=dest[0], y=dest[1]),
                facing=facing_toward(origin, dest),
                miss_end=Vec2(x=miss_x, y=miss_y),
            ),
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
        )
        return self.to_state()


    def _resolve_hold_person(self, caster: Unit, ability, target: Unit) -> GameState:
        from srd.w4_wards import effective_creature_type
        if effective_creature_type(target) != "humanoid":
            raise ValueError("That creature is not a Humanoid.")
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS", botanical_context=self.botanical_context)
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if not save.success:
            self._begin_concentration(caster, ability, [target])
            self._add_status(caster, target, ability.id, ["paralyzed", "incapacitated"], concentration=True)
            if "incapacitated" not in target.conditions:
                target.conditions.append("incapacitated")
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "save",
            actor=target.name,
            text=(
                f"{target.name} fails a Wisdom save and is Paralyzed."
                if not save.success
                else f"{target.name} succeeds on a Wisdom save."
            ),
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit" if not save.success else "miss",
            impact=ImpactSpec(
                style="buff",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    def _resolve_self_buff(self, caster: Unit, ability) -> GameState:
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        self._disarm()
        self.show_deployment_zone = False
        self._queue_self_sound(
            caster, ability, f"{caster.name} casts {ability.label}."
        )
        return self.to_state()

    def _resolve_magic_weapon(self, caster: Unit, ability, target: Unit) -> GameState:
        # Magic Weapon p146, rules/SRD_CC_v5.2.pdf: Bonus Action, Touch, 1 hour,
        # no Concentration; ends early if cast again by the same caster.
        self._spend_cast(caster, ability)
        for other in self.units.values():
            if other.timed_condition_sources.get("magic_weapon") == caster.id:
                other.timed_conditions.pop("magic_weapon", None)
                other.timed_condition_sources.pop("magic_weapon", None)
                other.conditions = [c for c in other.conditions if c != "magic_weapon"]
        self._set_timed(target, "magic_weapon", ability.duration_rounds, source=caster.id)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            text=f"{ability.label} empowers {target.name}'s weapon (+1 attack and damage).",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff", asset=ability.icon, origin=origin, target=dest
            ),
        )
        return self.to_state()

    def _resolve_barkskin(self, caster: Unit, ability, target: Unit) -> GameState:
        self._spend_cast(caster, ability)
        self._set_timed(target, "barkskin", ability.duration_rounds)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{ability.label} toughens {target.name}'s skin.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff", asset=ability.icon, origin=origin, target=dest
            ),
        )
        return self.to_state()

    def _resolve_flame_blade(self, caster: Unit, ability) -> GameState:
        rank = self._l2_effective_rank(ability)
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        self._l2_retain_rank(caster, ability.id, rank)
        if "flame_blade_attack" not in caster.granted_abilities:
            caster.granted_abilities = [
                *caster.granted_abilities,
                "flame_blade_attack",
            ]
        self._disarm()
        self.show_deployment_zone = False
        self._queue_self_sound(
            caster, ability, f"{caster.name} conjures a {ability.label}."
        )
        return self.to_state()

    def _resolve_lesser_restoration(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        found = [item for item in target.conditions if item in CURABLE]
        if not found:
            raise ValueError(NO_CONDITION_REASON)
        if len(found) > 1 and caster.controller == "player":
            from feature_choices import choose
            from models import DecisionOption
            picked, _ = choose(
                caster,
                "lesser_restoration",
                "Lesser Restoration",
                f"Choose which condition to end on {target.name}. Skip cancels without spending.",
                [DecisionOption(id=cond, label=cond.title()) for cond in found],
            )
            if picked == "skip":
                self._disarm()
                return self.to_state()
            if picked not in found:
                raise ValueError("Choose one of the target's curable conditions.")
            drop = picked
        else:
            drop = found[0]
        self._spend_cast(caster, ability)
        from srd.status import remove_status
        remove_status(target, condition=drop)
        target.conditions = [item for item in target.conditions if item != drop]
        if drop == "paralyzed":
            target.conditions = [
                item for item in target.conditions if item != "incapacitated"
            ]
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "heal",
            actor=caster.name,
            text=f"{ability.label} ends {drop} on {target.name}.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="heal", asset=ability.icon, origin=origin, target=dest
            ),
        )
        return self.to_state()

    def _resolve_divine_smite(self, caster: Unit, ability, target: Unit) -> GameState:
        if caster.last_weapon_hit_id != target.id:
            raise ValueError(NO_WEAPON_HIT_REASON)
        dice = Dice(self.rng)
        # Divine Smite p125, rules/SRD_CC_v5.2.pdf: 2d8 (+1d8 Fiend/Undead,
        # +1d8 per slot above 1); extra attack damage dice double on a critical hit.
        from srd.w4_wards import effective_creature_type
        extra = 1 if effective_creature_type(target) in {"undead", "fiend"} else 0
        rank_bonus = max(0, ability.slot_level - 1)
        dice_count = (2 + extra + rank_bonus) * (2 if caster.last_weapon_hit_critical else 1)
        faces = dice.roll_faces(dice_count, 8)
        damage = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        self._spend_cast(caster, ability)
        self._hurt(target, damage, dice, damage_type='radiant', source=caster, spell=ability.id,
                   critical=caster.last_weapon_hit_critical)
        caster.last_weapon_hit_id = ""
        caster.last_weapon_hit_critical = False
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"{ability.label} deals {damage} Radiant.",
            damage=damage,
            damage_faces=faces,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=damage,
            impact=ImpactSpec(
                style="buff", asset=ability.icon, origin=origin, target=dest
            ),
        )
        return self.to_state()

    def _resolve_shining_smite(self, caster: Unit, ability, target: Unit) -> GameState:
        if caster.last_weapon_hit_id != target.id:
            raise ValueError(NO_WEAPON_HIT_REASON)
        dice = Dice(self.rng)
        faces = dice.roll_faces(2, 6)
        damage = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        self._spend_cast(caster, ability)
        self._hurt(target, damage, dice, damage_type='radiant', source=caster, spell=ability.id)
        self._begin_concentration(caster, ability, [target])
        caster.last_weapon_hit_id = ""
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"{ability.label} deals {damage} Radiant.",
            damage=damage,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=damage,
            impact=ImpactSpec(
                style="buff", asset=ability.icon, origin=origin, target=dest
            ),
        )
        return self.to_state()

    def _resolve_mind_spike(self, caster: Unit, ability, target: Unit) -> GameState:
        # Mind Spike p149, rules/SRD_CC_v5.2.pdf: 3d8 Psychic (+1d8 per slot above 2),
        # half on WIS save; on fail, caster tracks target & target cannot Hide or
        # benefit from Invisible against the caster while concentrating.
        rank = self._l2_effective_rank(ability)
        from srd.c5_tier4 import update_tier4_meta
        update_tier4_meta(caster, overchannel_cast_spell=None)
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS", botanical_context=self.botanical_context)
        dice_count = 3 + rank - 2
        oc_faces = (
            self._tier4_apply_overchannel(
                caster, ability, dice, dice_count=dice_count, die_sides=8, slot_level=rank,
            )
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        faces = oc_faces if oc_faces is not None else self._maybe_empower(caster, dice.roll_faces(dice_count, 8), 8)
        damage = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        if save.success:
            damage = damage // 2
        self._spend_cast(caster, ability)
        self._hurt(target, damage, dice, damage_type='psychic', source=caster, spell=ability.id)
        if not save.success:
            self._begin_concentration(caster, ability, [target])
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        from combat import overshoot_tile

        miss_x, miss_y = overshoot_tile(
            (caster.position.x, caster.position.y),
            (target.position.x, target.position.y),
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=damage,
            projectile=ProjectileSpec(
                style="orb",
                asset=ability.projectile_asset or "mage_bolt",
                origin=origin,
                target=dest,
                facing=facing_toward(
                    (caster.position.x, caster.position.y),
                    (target.position.x, target.position.y),
                ),
                miss_end=Vec2(x=miss_x, y=miss_y),
            ),
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    def _resolve_ray_of_enfeeblement(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON", botanical_context=self.botanical_context)
        self._spend_cast(caster, ability)
        if not save.success:
            self._begin_concentration(caster, ability, [target])
        else:
            self._set_timed(target, "enfeebled_next", 1)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        from combat import overshoot_tile

        miss_x, miss_y = overshoot_tile(
            (caster.position.x, caster.position.y),
            (target.position.x, target.position.y),
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit" if not save.success else "miss",
            projectile=ProjectileSpec(
                style="orb",
                asset=ability.projectile_asset or "mage_bolt",
                origin=origin,
                target=dest,
                facing=facing_toward(
                    (caster.position.x, caster.position.y),
                    (target.position.x, target.position.y),
                ),
                miss_end=Vec2(x=miss_x, y=miss_y),
            ),
            save_ability="CON",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    def _resolve_spiritual_weapon(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        already = caster.concentrating_ability == "spiritual_weapon"
        if not already:
            rank = self._l2_effective_rank(ability)
            self._spend_cast(caster, ability)
            self._l2_retain_rank(caster, ability.id, rank)
            caster.spiritual_weapon_x = target.position.x
            caster.spiritual_weapon_y = target.position.y
            self._begin_concentration(caster, ability, [caster])
        else:
            rank = self._l2_source_rank(caster, ability.id)
            if not caster.bonus_available:
                raise ValueError("You already used your Bonus Action this turn.")
            wx = caster.spiritual_weapon_x
            wy = caster.spiritual_weapon_y
            if wx is None or wy is None:
                raise ValueError("Spiritual Weapon is not out.")
            dest = (target.position.x, target.position.y)
            # Spiritual Weapon p165, rules/SRD_CC_v5.2.pdf: move up to 20 ft (4 squares)
            # and repeat the attack against a creature within 5 ft (1 square) of it.
            dist = chebyshev_distance((wx, wy), dest)
            if dist > 5:
                raise ValueError("Target is beyond Spiritual Weapon's 20-foot move and 5-foot reach.")
            caster.bonus_available = False
            if dist > 1:
                best = min(
                    (
                        (x, y)
                        for x in range(max(0, dest[0] - 1), min(self.grid.width, dest[0] + 2))
                        for y in range(max(0, dest[1] - 1), min(self.grid.height, dest[1] + 2))
                        if chebyshev_distance((wx, wy), (x, y)) <= 4
                    ),
                    key=lambda cell: (chebyshev_distance((wx, wy), cell), cell),
                )
                caster.spiritual_weapon_x, caster.spiritual_weapon_y = best
        dice = Dice(self.rng)
        result = resolve_unit_attack(
            caster,
            target,
            dice,
            self.units.values(),
            attack_kind="melee",
            attack_bonus=unit_spell_attack_bonus(caster),
            damage_dice=1 + rank - 2,
            damage_die=8,
            damage_modifier=spellcasting_modifier(caster),
         botanical_context=self.botanical_context)
        self._disarm()
        self.show_deployment_zone = False
        return self._shield_attack(target, result, '_finish_spiritual_weapon', {'ability': ability, 'caster': caster, 'dice': dice, 'result': result, 'target': target, 'damage_dice': 1 + rank - 2, 'damage_die': 8, 'damage_modifier': spellcasting_modifier(caster)})

    def _finish_spiritual_weapon(self, *, ability, caster, dice, result, target, damage_dice, damage_die, damage_modifier, c5_damage_ready=False, half=False):
        if result.outcome == "hit":
            if not c5_damage_ready and self._offer_uncanny_dodge(target, attacker=caster, result=result,
                components=[(result.damage, 'force')], continuation='_finish_spiritual_weapon',
                context={'ability': ability, 'caster': caster, 'dice': dice, 'result': result, 'target': target, 'damage_dice': damage_dice, 'damage_die': damage_die, 'damage_modifier': damage_modifier, 'c5_damage_ready': True}):
                return self.to_state()
            from game_c5_rogue import attack_components
            self._hurt(target, result.damage, dice, damage_type='force', source=caster, spell=ability.id,
                critical=result.critical, components=attack_components([(result.damage, 'force')], half=half))
        origin = Vec2(
            x=caster.spiritual_weapon_x or caster.position.x,
            y=caster.spiritual_weapon_y or caster.position.y,
        )
        dest_v = Vec2(x=target.position.x, y=target.position.y)
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome=result.outcome,
            damage=result.damage if result.outcome == "hit" else 0,
            impact=ImpactSpec(
                style="buff", asset="spiritual_weapon", origin=origin, target=dest_v
            ),
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
        )
        return self.to_state()


    def _resolve_divine_spark_harm(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON", botanical_context=self.botanical_context)
        from srd.c5_tier4 import divine_spark_dice_count
        faces = dice.roll_faces(divine_spark_dice_count(caster.class_level), 8)
        damage = self._cut_damage_roll(caster, dice, sum(faces) + spellcasting_modifier(caster), ability.label)
        if save.success:
            damage = damage // 2
        dtype = "necrotic" if ability.id == "divine_spark_necrotic" else "radiant"
        self._spend_cast(caster, ability)
        self._hurt(target, damage, dice, damage_type=dtype, source=caster, spell=ability.id)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"{ability.label} deals {damage} {dtype.title()}.",
            damage=damage,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=damage,
            impact=ImpactSpec(
                style="column", asset="divine_spark_harm", origin=origin, target=dest
            ),
            save_ability="CON",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    def _resolve_turn_undead(self, caster: Unit, ability, targets=None, *, sear=False) -> GameState:
        from srd.c5_cleric import sear_dice
        if type(sear) is not bool:
            raise ValueError("Sear Undead requires an actual Use or Skip choice.")
        count = sear_dice(caster) if sear else 0
        if sear and not count:
            raise ValueError("Sear Undead is unavailable.")
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        origin = (caster.position.x, caster.position.y)
        reach = range_squares(30)
        turned: list[Unit] = []
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        from srd.w4_wards import effective_creature_type
        for other in (list(self.units.values()) if targets is None else targets):
            if effective_creature_type(other) != "undead" or other.hp <= 0 or other.dead:
                continue
            if chebyshev_distance(origin, (other.position.x, other.position.y)) > reach:
                continue
            from srd.status import protected_condition
            save = resolve_save(dice, target=other, score=other.wisdom, dc=dc, ability="WIS", botanical_context=self.botanical_context)
            if save.success:
                continue
            # Turn Undead applies each condition independently (Classes → Cleric,
            # rules/SRD_CC_v5.2.pdf); fear immunity does not negate incapacitation.
            for condition in ('frightened', 'incapacitated'):
                if condition in other.condition_immunities or protected_condition(other, caster, condition):
                    continue
                if condition not in other.conditions:
                    other.conditions.append(condition)
                other.timed_conditions[condition] = 10
            other.frightened_of = caster.id
            other.timed_conditions['turn_undead'] = 10
            turned.append(other)
        if count and turned:
            # Sear p37: one common roll, only these original WIS failures.
            faces = dice.roll_faces(count, 8)
            amount = self._cut_damage_roll(caster, dice, sum(faces), "Sear Undead")
            for target in turned:
                dealt = self._hurt(target, amount, dice, damage_type="radiant",
                    source=caster, spell=ability.id, preserve_turn=True)
                self._push_log("damage", actor=caster.name, target=target.name,
                    text=f"Sear Undead deals {dealt} Radiant damage.",
                    damage=dealt, damage_faces=faces, attack_name="Sear Undead")
        text = (
            f"{caster.name} turns {len(turned)} Undead."
            if turned
            else f"{caster.name} presents a holy symbol. Nothing is turned."
        )
        self._push_log("spell", actor=caster.name, text=text, attack_name=ability.label)
        primary = turned[0] if turned else caster
        self._queue_ability_playback(
            caster,
            primary,
            ability=ability,
            outcome="hit" if turned else "miss",
            impact=ImpactSpec(
                style="column",
                asset="turn_undead",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=primary.position.x, y=primary.position.y),
            ),
            target_ids=[item.id for item in turned],
        )
        return self.to_state()

    def _resolve_font_convert(self, caster: Unit, ability) -> GameState:
        if caster.spell_slots_1 <= 0:
            raise ValueError(FONT_NO_SLOT_REASON)
        caster.spell_slots_1 -= 1
        caster.feature_uses["sorcery_points"] = (
            caster.feature_uses.get("sorcery_points", 0) + 1
        )
        self._disarm()
        self._queue_self_sound(
            caster, ability, f"{caster.name} converts a spell slot into a Sorcery Point."
        )
        return self.to_state()

    def _resolve_font_create(self, caster: Unit, ability) -> GameState:
        if caster.feature_uses.get("sorcery_points", 0) < 2:
            raise ValueError(FONT_POINTS_REASON)
        if caster.spell_slots_1 >= caster.spell_slots_1_max + 1:
            raise ValueError(FONT_FULL_REASON)
        if not caster.bonus_available:
            raise ValueError("You already used your Bonus Action this turn.")
        caster.bonus_available = False
        caster.feature_uses["sorcery_points"] -= 2
        caster.spell_slots_1 += 1
        self._disarm()
        self._queue_self_sound(
            caster, ability, f"{caster.name} creates a 1st-level spell slot."
        )
        return self.to_state()

    def _resolve_metamagic(
        self, caster: Unit, ability, flag: str, cost: int
    ) -> GameState:
        left = caster.feature_uses.get("sorcery_points", 0)
        if left < cost:
            raise ValueError(FONT_POINTS_REASON)
        caster.feature_uses["sorcery_points"] = left - cost
        if flag not in caster.conditions:
            caster.conditions.append(flag)
        self._disarm()
        self._queue_self_sound(
            caster, ability, f"{caster.name} readies {ability.label}."
        )
        return self.to_state()

    def _resolve_wild_shape(self, caster: Unit, ability) -> GameState:
        forms = known_forms(caster)
        if len(forms) == 1:
            return self._assume_wild_shape(caster, ability, forms[0])
        options = [DecisionOption(id=form.id, label=form.label) for form in forms]
        if not options:
            raise ValueError("You have no known Wild Shape forms.")
        return self._offer_decision(caster, ability.label,
            "Choose a form. This spends one Wild Shape use and your Bonus Action.",
            kind="wild_shape", options=options)

    def _choose_wild_shape(self, caster: Unit, form_id: str, allocations: dict) -> GameState:
        from srd.abilities import get_ability

        ability = get_ability("wild_shape")
        enabled, reason, _ = self._ability_enablement(caster, ability, self.units.values())
        form = next((form for form in known_forms(caster) if form.id == form_id), None)
        if allocations or not self._is_own_turn(caster) or not enabled or form is None:
            raise ValueError(reason or "That Wild Shape form is unavailable.")
        self.pending_decision, self._decision_data = None, {}
        return self._assume_wild_shape(caster, ability, form)

    def _assume_wild_shape(self, caster: Unit, ability, form: Form) -> GameState:
        self._spend_cast(caster, ability)
        movement_remaining = caster.movement_remaining
        self._leave_wild_shape(caster)
        name, bonus, count, die, damage, damage_type = form.attack
        strength, dexterity, constitution = form.scores
        # Classes → Druid → Level 2: Wild Shape, rules/SRD_CC_v5.2.pdf.
        # Preserve mental scores, HP, creature type, languages, and concentration.
        changes = dict(kind=form.kind, portrait=None, size=form.size, strength=strength, dexterity=dexterity,
            constitution=constitution, armor_class=form.armor_class, melee_defense=form.armor_class,
            speed_feet=form.speed, movement_max=squares_from_speed(form.speed),
            darkvision_feet=form.darkvision, senses=[], attack_name=name, attack_kind="melee",
            attack_bonus=bonus, melee_attack=bonus, melee_damage=damage, damage_dice=count,
            damage_die=die, damage_modifier=damage, damage_type=damage_type, range_feet=5,
            armor_category="none", free_hands=0, weapon_properties=[], equipped_weapon_id="",
            projectile_asset=None, projectile_style=None, offhand_profile={}, dropped_weapon=False,
            damage_resistances=[], damage_immunities=[], damage_vulnerabilities=[],
            condition_immunities=[], save_advantages=[], sleeps=True)
        caster.wild_shape_backup = {key: deepcopy(getattr(caster, key)) for key in changes}
        for key, value in changes.items():
            setattr(caster, key, value)
        caster.movement_remaining = min(movement_remaining, caster.movement_max)
        caster.light_extra_ready = False
        self._attack_actions.pop(caster.id, None)
        caster.temp_hp = max(caster.temp_hp, caster.class_level)
        caster.conditions.append("wild_shape")
        caster.timed_conditions["wild_shape"] = max(1, caster.class_level // 2) * 600
        self._disarm()
        self.show_deployment_zone = False
        self._queue_self_sound(caster, ability, f"{caster.name} assumes {form.label} form.")
        return self.to_state()

    def _leave_wild_shape(self, caster: Unit) -> None:
        backup = caster.wild_shape_backup
        if not backup:
            return
        # Legacy Wolf saves also carry creature_type. Read only form-owned fields.
        for key in _WILD_SHAPE_RESTORE_FIELDS:
            if key in backup:
                setattr(caster, key, backup[key])
        if "melee_defense" not in backup:
            caster.melee_defense = caster.armor_class
        caster.movement_remaining = min(caster.movement_remaining, caster.movement_max)
        caster.wild_shape_backup = {}
        caster.timed_conditions.pop("wild_shape", None)
        caster.conditions = [item for item in caster.conditions if item != "wild_shape"]
        self._attack_actions.pop(caster.id, None)

    def _end_incapacitated_wild_shape(self, caster: Unit) -> None:
        if caster.wild_shape_backup:
            from srd.feature_rules import incapacitated
            if incapacitated(caster):
                self._leave_wild_shape(caster)

    def _resolve_wild_shape_end(self, caster: Unit, ability) -> GameState:
        if "wild_shape" not in caster.conditions:
            raise ValueError("You are not in Wild Shape.")
        if not caster.bonus_available:
            raise ValueError("You already used your Bonus Action this turn.")
        caster.bonus_available = False
        self._leave_wild_shape(caster)
        self._disarm()
        self._queue_self_sound(
            caster, ability, f"{caster.name} leaves Wild Shape."
        )
        return self.to_state()

    def _resolve_cunning_disengage(self, caster: Unit, ability) -> GameState:
        if not caster.bonus_available:
            raise ValueError("You already used your Bonus Action this turn.")
        caster.bonus_available = False
        self._set_timed(caster, "disengage", 1)
        self._disarm()
        self.show_deployment_zone = False
        self._queue_self_sound(
            caster, ability, f"{caster.name} Disengages (Cunning Action)."
        )
        return self.to_state()

    def _clear_turned_undead(self, source_id: str) -> None:
        for unit in self.units.values():
            if unit.frightened_of != source_id:
                continue
            self._end_turned_undead(unit)

    @staticmethod
    def _end_turned_undead(unit):
        unit.conditions = [c for c in unit.conditions if c not in {'frightened', 'incapacitated'}]
        for condition in ('turn_undead', 'frightened', 'incapacitated'):
            unit.timed_conditions.pop(condition, None)
        unit.frightened_of = ''
        from srd.status import sync_status
        sync_status(unit)

    def _acid_arrow_tick(self, target, source):
        meta = target.timed_spell_modifiers.get('acid_arrow', {})
        rank = meta.get("effective_rank", 2)
        if type(rank) is not int or rank < 2:
            raise ValueError("Acid Arrow has an invalid retained effective rank.")
        dice = Dice(self.rng)
        faces = dice.roll_faces(2 + rank - 2, 4)
        if source:
            faces = self._maybe_empower(source, faces, 4)
        amount = self._cut_damage_roll(source, dice, sum(faces), 'Acid Arrow')
        target.timed_spell_modifiers.pop('acid_arrow', None)
        self._hurt(target, amount, dice, damage_type=meta.get('damage_type', 'acid'), source=source)

    def _ready_metamagic(self, caster, ability):
        from srd.metamagic import known
        key = ability.id.removeprefix('metamagic_')
        if key == 'quickened':
            # Quickened Spell, Sorcerer p67, rules/SRD_CC_v5.2.pdf:
            # the backend readiness intent must honor the same current-turn
            # level-1+ guard shown by its action row, including free casting.
            enabled, reason, _ = self._ability_enablement(caster, ability, self.units.values())
            if not enabled:
                raise ValueError(reason)
        if not known(caster, key):
            # Existing demo fixtures retain their explicit two-option grant.
            if caster.metamagic_choices or key not in {'empowered', 'quickened'}:
                raise ValueError('Choose this Metamagic option at advancement first.')
            return self._resolve_metamagic(caster, ability, key, 1 if key == 'empowered' else 2)
        if key in {'empowered', 'seeking'}:
            raise ValueError('This option is offered automatically on its rolled trigger.')
        caster.metamagic_readied = '' if caster.metamagic_readied == key else key
        self._disarm()
        self._push_log('check', actor=caster.name, text=f'Metamagic: {caster.metamagic_readied or "none"}. Points are spent only when a spell is cast.')
        return self.to_state()

    def _c1_feature(self, caster, ability):
        if ability.id.startswith(("font_convert_slot", "font_create_slot")):
            # Font of Magic p66, rules/SRD_CC_v5.2.pdf. No action to convert;
            # creating uses one Bonus, exact rank cost and minimum level.
            from srd.c5_selected_spells import font_cost
            from srd.classes import kit_of_kind
            from srd.feature_rules import incapacitated
            ranks = {
                "font_convert_slot": 1, "font_create_slot": 1,
                "font_convert_slot_2": 2, "font_create_slot_2": 2,
                "font_convert_slot_3": 3, "font_create_slot_3": 3,
                "font_convert_slot_4": 4, "font_create_slot_4": 4,
                "font_convert_slot_5": 5, "font_create_slot_5": 5,
                "font_convert_slot_6": 6,
                "font_convert_slot_7": 7,
                "font_convert_slot_8": 8,
                "font_convert_slot_9": 9,
            }
            if ability.id not in ranks:
                raise ValueError("Unsupported Font slot rank.")
            rank = ranks[ability.id]
            if (kit_of_kind(caster.kind, caster.class_kit) != "sorcerer"
                    or caster.class_level < 2 or incapacitated(caster)):
                raise ValueError("Font of Magic is unavailable.")
            points = caster.feature_uses.get("sorcery_points")
            if type(points) is not int or not 0 <= points <= caster.class_level:
                raise ValueError("Sorcery Points require an actual represented value.")
            slots = getattr(caster, f"spell_slots_{rank}")
            if type(slots) is not int or slots < 0:
                raise ValueError("Spell slots require an actual represented value.")
            if "convert" in ability.id:
                if points >= caster.class_level:
                    raise ValueError("Already at your Sorcery Point maximum.")
                if slots <= 0:
                    raise ValueError("No slot of that level remains.")
                setattr(caster, f"spell_slots_{rank}", slots - 1)
                caster.feature_uses["sorcery_points"] = min(caster.class_level, points + rank)
            else:
                minimum = {1: 2, 2: 3, 3: 5, 4: 7, 5: 9}[rank]
                if caster.class_level < minimum:
                    raise ValueError(f"Level-{rank} slot creation requires Sorcerer level {minimum}.")
                cost = font_cost(rank)
                if points < cost:
                    raise ValueError(f"Need {cost} Sorcery Points.")
                if not caster.bonus_available:
                    raise ValueError("You already used your Bonus Action this turn.")
                caster.bonus_available = False
                caster.feature_uses["sorcery_points"] = points - cost
                setattr(caster, f"spell_slots_{rank}", slots + 1)
        else:
            from srd.abilities import enablement
            enabled, reason, _ = enablement(caster, ability, self.units.values())
            if not enabled:
                raise ValueError(reason)
            if ability.id == "divine_sense":
                self._spend_cast(caster, ability)
                caster.timed_conditions['divine_sense'] = 100
            elif ability.id == "end_sacred_weapon":
                caster.sacred_weapon = {}
                caster.timed_conditions.pop('sacred_weapon', None)
            else:
                raise ValueError("Unsupported class feature.")
        self._disarm()
        self._queue_self_sound(caster, ability, f'{caster.name}: {ability.label}.')
        return self.to_state()

    def _resolve_hold_people(self, caster, ability, targets):
        if any(target.creature_type != 'humanoid' for target in targets):
            raise ValueError('Hold Person requires Humanoids.')
        self._spend_cast(caster, ability)
        # Nobody is held yet: `_begin_concentration` would mark its targets Paralyzed before
        # they roll, and a target that saves would keep it (Spell Descriptions -> Hold Person,
        # rules/SRD_CC_v5.2.pdf). `_add_status` below applies it to those who fail.
        self._begin_concentration(caster, ability, [])
        affected = []
        for target in targets:
            if self._status_save(target, 'WIS', unit_spell_save_dc(caster, ability.id), source=caster):
                continue
            if 'paralyzed' in target.condition_immunities:
                continue
            self._add_status(caster, target, ability.id, ['paralyzed', 'incapacitated'], concentration=True)
            affected.append(target.id)
        caster.concentration_target_ids = affected
        if not affected:
            self._end_concentration(caster.id)
        self._disarm()
        self._queue_ability_playback(caster, targets[0], ability=ability,
            outcome='hit' if affected else 'miss', target_ids=affected)
        return self.to_state()
