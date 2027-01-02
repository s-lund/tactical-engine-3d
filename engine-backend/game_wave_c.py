"""C2 Wave C spell resolvers, Grease non-Concentration areas, and lifecycle hooks.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from combat import (
    can_attack_target,
    facing_toward,
    is_ranged,
    overshoot_tile,
    resolve_unit_attack,
)
from los import has_los, occluder_cells
from models import (
    AreaEffect,
    DecisionOption,
    ImpactSpec,
    ProjectileSpec,
    Unit,
    Vec2,
)
from srd.abilities import (
    spellcasting_modifier,
    unit_spell_attack_bonus,
    unit_spell_save_dc,
)
from srd.dice import Dice
from srd.status import remove_status
from srd.wave_c import (
    RESISTANCE_DAMAGE_TYPES,
    SANCTUARY_DAMAGING_SPELLS,
    choose_preferred_damage_type,
    grease_square_cells,
    has_hideous_laughter,
    is_shillelagh_weapon,
    resistance_source,
    sanctuary_warded,
    true_strike_extra_dice,
)

if TYPE_CHECKING:
    from game import GameSession


class WaveCMixin:
    # ------------------------------------------------------------------
    # Area aiming & shapes (Grease)
    # ------------------------------------------------------------------

    def _wave_c_area_aim_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        origin = (caster.position.x, caster.position.y)
        max_steps = ability.range_feet // 5
        return [
            Vec2(x=x, y=y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if max(abs(x - origin[0]), abs(y - origin[1])) <= max_steps
            and (x, y) not in blockers
            and (x, y) not in self.void_tiles
            and (origin == (x, y) or has_los(origin, (x, y), blockers))
        ]

    def _wave_c_area_shape(self: GameSession, caster: Unit, ability, aim: Vec2) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        return grease_square_cells(
            (aim.x, aim.y),
            width=self.grid.width,
            height=self.grid.height,
            blockers=blockers,
            void_tiles=self.void_tiles,
        )

    def _resolve_wave_c_area(self: GameSession, caster: Unit, ability, aim: Vec2, candidates: list[Unit], action=None):
        """Grease p137, rules/SRD_CC_v5.2.pdf (non-Concentration 10-ft square)."""
        from srd.metamagic import begin

        if aim not in self._wave_c_area_aim_tiles(caster, ability):
            raise ValueError("That area is no longer available.")
        cells = self._wave_c_area_shape(caster, ability, aim)
        if not cells:
            raise ValueError("No valid ground tiles in that area.")
        begin(self, caster, ability, targets=candidates)
        self._spend_cast(caster, ability)
        meta = dict(caster.metamagic_cast) if caster.metamagic_cast.get("spell") == "grease" else {}
        rounds = meta.get("duration", ability.duration_rounds) if meta.get("modifier") == "extended" else ability.duration_rounds
        dc = unit_spell_save_dc(caster, "grease")
        seq = len(caster.area_effects) + 1
        area = AreaEffect(
            id=f"{caster.id}:grease:{self.round_number}:{seq}",
            ability_id="grease",
            source_id=caster.id,
            origin=aim,
            tiles=cells,
            slot_level=ability.slot_level,
            meta={
                "non_concentration": True,
                "rounds_left": rounds,
                "dc": dc,
                "metamagic": meta,
            },
        )
        caster.area_effects.append(area)
        from game_botanical_scene_elapsed import register_source_area
        register_source_area(self, area)
        self._refresh_area_projection()
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} casts Grease (10-ft square of Difficult Terrain, DC {dc}).",
        )
        area_cells = {(t.x, t.y) for t in cells}
        for unit in sorted(self.units.values(), key=lambda u: u.id):
            if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
                continue
            if set(unit.occupied_cells()).intersection(area_cells):
                self._grease_save(unit, area, trigger="cast")
        self._disarm()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="grease",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
            ),
        )
        return self.to_state()

    def _grease_save(self: GameSession, unit: Unit, area: AreaEffect, *, trigger: str) -> None:
        if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
            return
        if "prone" in unit.conditions:
            return
        dc = int(area.meta.get("dc") or 12)
        source = self.units.get(area.source_id)
        saved = self._status_save(
            unit,
            "DEX",
            dc,
            condition="prone",
            source=source,
            metamagic=area.meta.get("metamagic"),
        )
        if not saved and "prone" not in unit.condition_immunities:
            if "prone" not in unit.conditions:
                unit.conditions.append("prone")
            self._push_log(
                "spell",
                actor=unit.name,
                text=f"{unit.name} slips on Grease ({trigger}) and falls Prone.",
            )

    def _tick_non_concentration_areas(self: GameSession, controller: str, *, unit_id: str | None = None) -> None:
        changed = False
        for caster in list(self.units.values()):
            if unit_id is not None and caster.id != unit_id:
                continue
            if caster.controller != controller:
                continue
            kept: list[AreaEffect] = []
            for area in caster.area_effects:
                if area.meta.get("non_concentration"):
                    left = int(area.meta.get("rounds_left", 1)) - 1
                    area.meta["rounds_left"] = left
                    if left <= 0:
                        changed = True
                        continue
                kept.append(area)
            caster.area_effects = kept
        if changed:
            self._refresh_area_projection()

    def _wave_c_walk_step(
        self: GameSession,
        unit: Unit,
        prev_xy: tuple[int, int],
        next_xy: tuple[int, int],
        *,
        planning: bool = False,
    ) -> None:
        if planning or unit.dead or unit.hp <= 0 or unit.controller == "scenery":
            return
        prev_cells = {
            (prev_xy[0] + dx, prev_xy[1] + dy)
            for dy in range(unit.footprint_h)
            for dx in range(unit.footprint_w)
        }
        next_cells = {
            (next_xy[0] + dx, next_xy[1] + dy)
            for dy in range(unit.footprint_h)
            for dx in range(unit.footprint_w)
        }
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id != "grease":
                    continue
                area_cells = {(t.x, t.y) for t in area.tiles}
                entered = bool(next_cells.intersection(area_cells)) and not bool(prev_cells.intersection(area_cells))
                if entered:
                    self._grease_save(unit, area, trigger="entry")

    def _wave_c_end_turn(self: GameSession, unit: Unit) -> None:
        if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
            return
        unit_cells = set(unit.occupied_cells())
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id != "grease":
                    continue
                area_cells = {(t.x, t.y) for t in area.tiles}
                if unit_cells.intersection(area_cells):
                    self._grease_save(unit, area, trigger="turn end")

    # ------------------------------------------------------------------
    # Wave C spell resolvers
    # ------------------------------------------------------------------

    def _apply_dash_movement(self: GameSession, unit: Unit) -> float:
        from srd.mastery import effective_speed

        extra = (
            self._measured_dash_increase(unit)
            if self.botanical_context is not None
            else effective_speed(unit)
        )
        if set(unit.conditions) & {"restrained", "grappled"}:
            extra = 0.0
        unit.movement_remaining = round(unit.movement_remaining + extra, 4)
        if self.botanical_context is not None:
            self._record_measured_dash(unit, extra)
        return float(extra)

    def _resolve_wave_c_spell(self: GameSession, caster: Unit, ability, targets: list[Unit], action=None):
        from feature_choices import choose
        from srd.metamagic import begin

        spell = ability.id

        if spell == "resistance":
            # Spell Descriptions → Resistance p158, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            choice, _ = choose(
                caster,
                "resistance",
                "Resistance",
                f"Choose a damage type to ward {target.name} against (-1d4 once per turn).",
                [DecisionOption(id=dtype, label=dtype.title()) for dtype in RESISTANCE_DAMAGE_TYPES],
            )
            if choice not in RESISTANCE_DAMAGE_TYPES:
                raise ValueError("Choose a damage type for Resistance.")
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [target])
            self._add_status(
                caster,
                target,
                "resistance",
                ["resistance"],
                rounds=ability.duration_rounds,
                concentration=True,
                damage_type=choice,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name} casts Resistance ({choice.title()}) on {target.name}.",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="resistance",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "shillelagh":
            # Spell Descriptions → Shillelagh p162, rules/SRD_CC_v5.2.pdf.
            if not is_shillelagh_weapon(caster):
                raise ValueError("Shillelagh requires holding a Club or Quarterstaff.")
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            remove_status(caster, spell="shillelagh")
            self._add_status(
                caster,
                caster,
                "shillelagh",
                ["shillelagh"],
                rounds=ability.duration_rounds,
                concentration=False,
                weapon=caster.attack_name,
                weapon_id=caster.equipped_weapon_id,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Shillelagh on {caster.attack_name} (spellcasting mod, Force/normal damage).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="shillelagh",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "true_strike":
            return self._resolve_true_strike(caster, ability, targets[0])

        if spell == "bane":
            # Spell Descriptions → Bane p109, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            dc = unit_spell_save_dc(caster, "bane")
            affected: list[Unit] = []
            for target in targets:
                saved = self._status_save(target, "CHA", dc, source=caster)
                if not saved:
                    affected.append(target)
            if affected:
                self._begin_concentration(caster, ability, affected)
                for target in affected:
                    self._add_status(
                        caster,
                        target,
                        "bane",
                        ["bane"],
                        rounds=ability.duration_rounds,
                        concentration=True,
                        slot=ability.slot_level,
                    )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Bane ({len(affected)}/{len(targets)} affected; -1d4 to attacks and saves).",
            )
            self._disarm()
            focus = targets[0]
            self._queue_ability_playback(
                caster,
                focus,
                ability=ability,
                outcome="hit" if affected else "miss",
                impact=ImpactSpec(
                    style="buff",
                    asset="bane",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=focus.position.x, y=focus.position.y),
                ),
            )
            return self.to_state()

        if spell == "divine_favor":
            # Spell Descriptions → Divine Favor p125, rules/SRD_CC_v5.2.pdf (no Concentration).
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                caster,
                "divine_favor",
                ["divine_favor"],
                rounds=ability.duration_rounds,
                concentration=False,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Divine Favor (+1d4 Radiant on weapon hits for 1 minute).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="divine_favor",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "expeditious_retreat":
            # Spell Descriptions → Expeditious Retreat p128, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "expeditious_retreat",
                ["expeditious_retreat"],
                rounds=ability.duration_rounds,
                concentration=True,
            )
            extra = self._apply_dash_movement(caster)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Expeditious Retreat and Dashes (+{int(extra * 5)} ft movement).",
            )
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="expeditious_retreat",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "expeditious_dash":
            if caster.concentrating_ability != "expeditious_retreat":
                raise ValueError("Expeditious Retreat is not active.")
            self._spend_cast(caster, ability)
            extra = self._apply_dash_movement(caster)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} uses Expeditious Dash (+{int(extra * 5)} ft movement).",
            )
            self._disarm()
            self._recompute_reachable(caster)
            return self.to_state()

        if spell == "hideous_laughter":
            # Spell Descriptions → Hideous Laughter p140, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            dc = unit_spell_save_dc(caster, "hideous_laughter")
            affected = []
            for target in targets:
                saved = self._status_save(target, "WIS", dc, condition="incapacitated", source=caster)
                if not saved:
                    affected.append(target)
            if affected:
                self._begin_concentration(caster, ability, affected)
                for target in affected:
                    self._add_status(
                        caster,
                        target,
                        "hideous_laughter",
                        ["prone", "incapacitated"],
                        rounds=ability.duration_rounds,
                        concentration=True,
                        slot=ability.slot_level,
                    )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Hideous Laughter ({len(affected)}/{len(targets)} Prone and Incapacitated).",
            )
            self._disarm()
            focus = targets[0]
            self._queue_ability_playback(
                caster,
                focus,
                ability=ability,
                outcome="hit" if affected else "miss",
                impact=ImpactSpec(
                    style="buff",
                    asset="hideous_laughter",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=focus.position.x, y=focus.position.y),
                ),
            )
            return self.to_state()

        if spell == "ice_knife":
            # Spell Descriptions → Ice Knife p142, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            if self._check_sanctuary_spell(caster, ability, target):
                return self.to_state()
            return self._resolve_spell_attack(
                caster,
                ability,
                target,
                damage_dice=1,
                damage_die=10,
                damage_type="piercing",
                damage_modifier=0,
                melee=False,
                after=(
                    "_finish_ice_knife_burst",
                    {
                        "caster_id": caster.id,
                        "target_id": target.id,
                        "slot_level": ability.slot_level,
                    },
                ),
            )

        if spell == "longstrider":
            # Spell Descriptions → Longstrider p146, rules/SRD_CC_v5.2.pdf (no Concentration).
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            for target in targets:
                already = "longstrider" in target.conditions
                self._add_status(
                    caster,
                    target,
                    "longstrider",
                    ["longstrider"],
                    rounds=ability.duration_rounds,
                    concentration=False,
                )
                if not already and (
                    self.active_unit_id == target.id
                    or (not self.initiative_order and target.controller == caster.controller)
                ):
                    target.movement_remaining = round(target.movement_remaining + 2, 4)
            names = ", ".join(t.name for t in targets)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Longstrider on {names} (+10 ft Speed for 1 hour).",
            )
            self._disarm()
            self._recompute_reachable(caster)
            focus = targets[0]
            self._queue_ability_playback(
                caster,
                focus,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="longstrider",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=focus.position.x, y=focus.position.y),
                ),
            )
            return self.to_state()

        if spell == "sanctuary":
            # Spell Descriptions → Sanctuary p159, rules/SRD_CC_v5.2.pdf (no Concentration).
            target = targets[0]
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                target,
                "sanctuary",
                ["sanctuary"],
                rounds=ability.duration_rounds,
                concentration=False,
            )
            dc = unit_spell_save_dc(caster, "sanctuary")
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name} casts Sanctuary on {target.name} (WIS save DC {dc}).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="sanctuary",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        return None

    # ------------------------------------------------------------------
    # True Strike & Ice Knife follow-up finishers
    # ------------------------------------------------------------------

    def _resolve_true_strike(self: GameSession, caster: Unit, ability, target: Unit):
        """Spell Descriptions → True Strike p170, rules/SRD_CC_v5.2.pdf."""
        from srd.metamagic import begin

        if caster.dropped_weapon or not caster.attack_name or caster.attack_name == "Unarmed Strike":
            raise ValueError("True Strike requires a held weapon.")
        if self._check_sanctuary_spell(caster, ability, target):
            return self.to_state()
        begin(self, caster, ability, targets=[target])
        self._spend_cast(caster, ability)
        self._break_sanctuary_if_active(caster, reason="attack roll")
        self._status_break_invisibility(caster)
        dice = Dice(self.rng)
        bless_d4 = dice.roll(1, 4) if "blessed" in caster.conditions else 0
        gb_adv = target.guiding_bolt_advantage_sides > 0
        spell_atk = unit_spell_attack_bonus(caster, "true_strike")
        spell_mod = spellcasting_modifier(caster, "true_strike")
        kind = caster.attack_kind
        result = resolve_unit_attack(
            caster,
            target,
            dice,
            self.units.values(),
            advantage=gb_adv,
            extra_bonus=bless_d4,
            extra_disadvantage="vicious_mockery" in caster.conditions,
            attack_kind=kind,
            attack_bonus=spell_atk,
            damage_dice=caster.damage_dice,
            damage_die=caster.damage_die,
            damage_modifier=spell_mod,
            botanical_context=self.botanical_context,
        )
        self._end_hide_if_any(caster, "attack roll")
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(caster, "Action")
        if "vicious_mockery" in caster.conditions:
            caster.conditions = [c for c in caster.conditions if c != "vicious_mockery"]
        if gb_adv:
            target.guiding_bolt_advantage_sides = 0
        self._disarm()
        self.show_deployment_zone = False
        return self._shield_attack(
            target,
            result,
            "_finish_true_strike",
            {
                "caster": caster,
                "target": target,
                "ability": ability,
                "dice": dice,
                "result": result,
                "bless_d4": bless_d4,
                "spell_atk": spell_atk,
                "spell_mod": spell_mod,
            },
            weapon=True,
            profile_unit=caster,
        )

    def _finish_true_strike(
        self: GameSession,
        *,
        caster: Unit,
        target: Unit,
        ability,
        dice: Dice,
        result,
        bless_d4: int,
        spell_atk: int,
        spell_mod: int,
    ):
        origin = (caster.position.x, caster.position.y)
        dest = (target.position.x, target.position.y)
        hit = result.outcome == "hit"
        chosen_type = choose_preferred_damage_type(target, "radiant", caster.damage_type or "bludgeoning")
        total_damage = 0
        if hit:
            base = result.damage
            if "enlarged" in caster.conditions:
                base += dice.roll(2 if result.critical else 1, 4)
            elif "reduced" in caster.conditions and base > 0:
                base = max(1, base - dice.roll(1, 4))
            extra_d6_count = true_strike_extra_dice(caster.class_level)
            radiant_extra = (
                dice.roll(extra_d6_count * (2 if result.critical else 1), 6)
                if extra_d6_count > 0
                else 0
            )
            if "divine_favor" in caster.conditions:
                radiant_extra += dice.roll(2 if result.critical else 1, 4)
            from srd.c5_l6_12_classes import hunters_mark_damage_die
            mark_extra = (
                dice.roll(2 if result.critical else 1, hunters_mark_damage_die(caster))
                if caster.concentrating_ability == "hunters_mark"
                and target.id in caster.concentration_target_ids
                else 0
            )
            comps = [(base, chosen_type)]
            if radiant_extra:
                comps.append((radiant_extra, "radiant"))
            if mark_extra:
                comps.append((mark_extra, "force"))
            total_damage = self._hurt(
                target,
                base + radiant_extra + mark_extra,
                dice,
                damage_type=chosen_type,
                source=caster,
                critical=result.critical,
                components=comps,
                spell="true_strike",
            )
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=(
                    f"{caster.name}'s True Strike ({caster.attack_name}) hits {target.name} "
                    f"for {total_damage} {chosen_type.title()} damage"
                    + (f" (+{radiant_extra} Radiant)" if radiant_extra and chosen_type != "radiant" else "")
                    + "."
                ),
                damage=total_damage,
                critical=result.critical,
                attack_name="True Strike",
            )
        else:
            self._push_log(
                "attack",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name}'s True Strike ({caster.attack_name}) misses {target.name} ({result.d20_total} vs AC {result.target_ac}).",
                d20=result.d20,
                d20_total=result.d20_total,
                target_ac=result.target_ac,
                hit=False,
                attack_name="True Strike",
            )
        ranged = is_ranged(caster)
        projectile = None
        if ranged:
            miss_x, miss_y = overshoot_tile(origin, dest)
            from models import weapon_projectile_asset
            projectile = ProjectileSpec(
                style=caster.projectile_style or "orb",
                asset=weapon_projectile_asset(caster),
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=dest[0], y=dest[1]),
                facing=facing_toward(origin, dest),
                miss_end=Vec2(x=miss_x, y=miss_y),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome=result.outcome,
            damage=total_damage,
            projectile=projectile,
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            advantage=result.advantage,
            disadvantage=result.disadvantage,
            critical=result.critical,
        )
        return self.to_state()

    def _finish_ice_knife_burst(
        self: GameSession,
        *,
        caster_id: str,
        target_id: str,
        slot_level: int,
        result,
    ):
        """Ice Knife p142: hit or miss, shard explodes in 5-ft radius for (1+slot)d6 Cold (DEX save negates)."""
        caster = self.units.get(caster_id)
        target = self.units.get(target_id)
        if caster is None or target is None:
            return self.to_state()
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, "ice_knife")
        meta = caster.metamagic_cast if caster.metamagic_cast.get("spell") == "ice_knife" else {}
        burst_type = meta.get("damage_type") or caster.spell_modifiers.get("ice_knife", {}).get("damage_type") or "cold"
        count = 1 + max(1, slot_level)
        oc_faces = None
        if hasattr(self, "_tier4_apply_overchannel"):
            from srd.abilities import get_ability
            ik_ab = get_ability("ice_knife")
            if ik_ab is not None:
                oc_faces = self._tier4_apply_overchannel(
                    caster, ik_ab, dice, dice_count=count, die_sides=6, slot_level=slot_level,
                )
        faces = oc_faces if oc_faces is not None else self._maybe_empower(caster, dice.roll_faces(count, 6), 6)
        raw_damage = self._cut_damage_roll(caster, dice, sum(faces), "Ice Knife")
        target_cells = list(target.occupied_cells())
        victims: list[Unit] = []
        for u in sorted(self.units.values(), key=lambda x: x.id):
            if u.dead or u.hp <= 0 or u.controller == "scenery":
                continue
            if u.id == target.id or any(
                max(abs(ax - bx), abs(ay - by)) <= 1
                for ax, ay in u.occupied_cells()
                for bx, by in target_cells
            ):
                victims.append(u)
        self._push_log(
            "spell",
            actor=caster.name,
            target=target.name,
            text=f"Ice Knife explodes around {target.name} ({count}d6 = {raw_damage} {burst_type.title()}, DEX save DC {dc}).",
        )
        for victim in victims:
            saved = self._status_save(victim, "DEX", dc, source=caster, metamagic=meta)
            if not saved:
                dealt = self._hurt(
                    victim,
                    raw_damage,
                    dice,
                    damage_type=burst_type,
                    source=caster,
                    spell="ice_knife",
                )
                self._push_log(
                    "damage",
                    actor=caster.name,
                    target=victim.name,
                    text=f"Ice Knife shard deals {dealt} {burst_type.title()} damage to {victim.name}.",
                    damage=dealt,
                    attack_name="Ice Knife",
                )
        return self.to_state()

    # ------------------------------------------------------------------
    # Lifecycle hooks: Resistance, Hideous Laughter, Sanctuary
    # ------------------------------------------------------------------

    def _apply_resistance_reduction(
        self: GameSession,
        unit: Unit,
        post_trait_components: list[tuple[int, str]],
        dice: Dice,
    ) -> int:
        """Resistance p158: reduce total damage of the chosen type by 1d4, once per turn."""
        effect = resistance_source(unit)
        if effect is None:
            return 0
        chosen = (effect.get("damage_type") or "").lower()
        if not chosen:
            return 0
        used: set[str] = getattr(self, "_resistance_used_this_turn", set())
        if unit.id in used:
            return 0
        matching = sum(val for val, kind in post_trait_components if val > 0 and kind.lower() == chosen)
        if matching <= 0:
            return 0
        roll = dice.roll(1, 4)
        reduced = min(matching, roll)
        used.add(unit.id)
        self._resistance_used_this_turn = used
        self._push_log(
            "spell",
            actor=unit.name,
            text=f"{unit.name}'s Resistance reduces {chosen.title()} damage by {reduced} (1d4={roll}).",
        )
        return reduced

    def _hideous_laughter_damage_save(self: GameSession, unit: Unit, amount: int) -> None:
        """Hideous Laughter p140: repeat WIS save with Advantage each time target takes damage."""
        if amount <= 0 or unit.hp <= 0 or unit.dead or not has_hideous_laughter(unit):
            return
        for effect in list(unit.status_sources):
            if effect.get("spell") != "hideous_laughter":
                continue
            source = self.units.get(effect["source"])
            if self._status_save(
                unit,
                "WIS",
                effect["dc"],
                advantage=True,
                condition="incapacitated",
                source=source,
                metamagic=effect.get("metamagic"),
            ):
                remove_status(unit, spell="hideous_laughter", source=effect["source"])
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Damage shakes {unit.name} out of Hideous Laughter.",
                )
        self._prune_status_concentration()

    def _break_sanctuary_if_active(self: GameSession, unit: Unit, *, reason: str, exclude_spell: str = "") -> None:
        """Sanctuary p159: ends if warded creature makes an attack roll, casts a spell, or deals damage."""
        if exclude_spell == "sanctuary":
            return
        if sanctuary_warded(unit) is None:
            return
        remove_status(unit, spell="sanctuary")
        self._push_log(
            "spell",
            actor=unit.name,
            text=f"{unit.name}'s Sanctuary ends ({reason}).",
        )

    def _check_sanctuary_weapon(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        *,
        opportunity: bool = False,
        cleave: bool = False,
        horde: bool = False,
        multiattack: bool = False,
    ) -> tuple[str, Unit | None]:
        """Sanctuary p159 weapon-attack intercept.

        Returns ('proceed', defender), ('redirect', alternate_defender), or ('blocked', None).
        AI auto-redirects to another legal target in range if available; otherwise attack is lost.
        """
        effect = sanctuary_warded(defender)
        if effect is None:
            return ("proceed", defender)
        dc = int(effect.get("dc") or 12)
        source = self.units.get(effect["source"])
        saved = self._status_save(attacker, "WIS", dc, source=source)
        if saved:
            return ("proceed", defender)
        if attacker.controller == "ai" and not opportunity:
            occupied = self._occupied(except_unit_id=attacker.id)
            alternates = [
                u
                for u in self._living("player")
                if u.id != defender.id
                and can_attack_target(
                    self.grid,
                    attacker,
                    u,
                    occupied,
                    self.units.values(),
                    botanical_context=self.botanical_context,
                )
            ]
            alternates.sort(key=lambda u: (sanctuary_warded(u) is not None, u.id))
            if alternates:
                alt = alternates[0]
                self._push_log(
                    "spell",
                    actor=attacker.name,
                    target=alt.name,
                    text=f"Sanctuary turns {attacker.name} away from {defender.name}; {attacker.name} redirects to {alt.name}.",
                )
                return ("redirect", alt)
        # Lose the attack: spend the attack cost if applicable.
        if opportunity:
            attacker.reaction_available = False
        elif not (cleave or horde or multiattack):
            self._consume_weapon_attack_cost(attacker)
        self._push_log(
            "spell",
            actor=attacker.name,
            target=defender.name,
            text=f"{attacker.name} fails WIS save vs Sanctuary on {defender.name} and loses the attack.",
        )
        return ("blocked", None)

    def _consume_weapon_attack_cost(self: GameSession, attacker: Unit) -> None:
        if self._remaining_attack_strikes(attacker):
            self._attack_actions[attacker.id] = max(0, self._attack_actions[attacker.id] - 1)
        elif attacker.action_available:
            attacker.action_available = False
        elif attacker.extra_action:
            attacker.extra_action = False
        elif attacker.light_extra_ready and attacker.bonus_available:
            attacker.bonus_available = False
            attacker.light_extra_ready = False

    def _check_sanctuary_spell(self: GameSession, caster: Unit, ability, target: Unit) -> bool:
        """Sanctuary p159 targeted-damaging-spell intercept. Returns True if spell is lost."""
        if ability.id not in SANCTUARY_DAMAGING_SPELLS:
            return False
        effect = sanctuary_warded(target)
        if effect is None:
            return False
        dc = int(effect.get("dc") or 12)
        source = self.units.get(effect["source"])
        saved = self._status_save(caster, "WIS", dc, source=source)
        if saved:
            return False
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell",
            actor=caster.name,
            target=target.name,
            text=f"{caster.name} fails WIS save vs Sanctuary on {target.name} and loses {ability.label}.",
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="miss",
            impact=ImpactSpec(
                style="buff",
                asset="sanctuary",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
        )
        return True
