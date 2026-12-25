"""C2 Wave D1 spell resolvers, Darkness light-dispelling, Suggestion AI, Jump Leap, and Levitate.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from combat import chebyshev_distance, facing_toward
from los import has_los, occluder_cells
from models import (
    AreaEffect,
    DecisionOption,
    ImpactSpec,
    Unit,
    Vec2,
)
from pathfinding import dijkstra_reachable
from runtime_ids import new_id
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.grapple import refresh_grapples
from srd.status import remove_status
from srd.wave_d import (
    SUGGESTION_MODES,
    darkness_sphere_cells,
    heat_metal_source_for_caster,
    jump_leap_tiles,
    levitate_target_for_caster,
    metal_options_for,
    suggestion_effect,
)

if TYPE_CHECKING:
    from game import GameSession


class WaveDMixin:
    # ------------------------------------------------------------------
    # Darkness area aiming, shape, light-dispelling, and resolution
    # ------------------------------------------------------------------

    def _wave_d_area_aim_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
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
            and (origin == (x, y) or has_los(origin, (x, y), blockers))
        ]

    def _wave_d_area_shape(self: GameSession, caster: Unit, ability, aim: Vec2) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        return darkness_sphere_cells(
            (aim.x, aim.y),
            width=self.grid.width,
            height=self.grid.height,
            blockers=blockers,
        )

    def _dispel_light_in_darkness(self: GameSession, darkness_cells: set[tuple[int, int]]) -> None:
        """Darkness p122: dispel overlapping Bright/Dim Light from spells of level 2 or lower."""
        if not darkness_cells:
            return
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"), "", ""
        )

        def _sphere_overlaps(origin: tuple[int, int], reach_squares: int) -> bool:
            for tx, ty in darkness_cells:
                dist = math.hypot(tx - origin[0], ty - origin[1])
                if dist <= reach_squares + 1e-9 and (
                    dist == 0 or has_los(origin, (tx, ty), blockers - {(tx, ty)})
                ):
                    return True
            return False

        # 1) Area light spells of level <= 2 (Flaming Sphere L2, Moonbeam L2)
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id == "flaming_sphere" and area.slot_level <= 2:
                    if _sphere_overlaps((area.origin.x, area.origin.y), 8):
                        self._push_log(
                            "spell",
                            actor=source.name,
                            text=f"Darkness dispels {source.name}'s Flaming Sphere.",
                        )
                        self._end_concentration(source.id)
                        break
                elif area.ability_id == "moonbeam" and area.slot_level <= 2:
                    if darkness_cells.intersection((t.x, t.y) for t in area.tiles):
                        self._push_log(
                            "spell",
                            actor=source.name,
                            text=f"Darkness dispels {source.name}'s Moonbeam.",
                        )
                        self._end_concentration(source.id)
                        break
                elif area.ability_id == "dancing_lights" and area.slot_level <= 2:
                    if darkness_cells.intersection((t.x, t.y) for t in area.tiles):
                        self._push_log(
                            "spell",
                            actor=source.name,
                            text=f"Darkness dispels {source.name}'s Dancing Lights.",
                        )
                        self._end_concentration(source.id)
                        break

        # 2) Unit-carried light spells of level <= 2
        # Produce Flame (L0, 40 ft), Flame Blade (L2, 20 ft), Starry Wisp (L0, 10 ft), Faerie Fire (L1, 10 ft)
        for unit in list(self.units.values()):
            pos = (unit.position.x, unit.position.y)
            if "produce_flame" in unit.conditions and _sphere_overlaps(pos, 8):
                unit.conditions = [c for c in unit.conditions if c != "produce_flame"]
                unit.timed_conditions.pop("produce_flame", None)
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Darkness dispels Produce Flame on {unit.name}.",
                )
            if "light" in unit.conditions and _sphere_overlaps(pos, 8):
                remove_status(unit, spell="light")
                unit.conditions = [c for c in unit.conditions if c != "light"]
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Darkness dispels Light on {unit.name}.",
                )
            from srd.w4_survival import is_continual_flame_lit
            if is_continual_flame_lit(unit) and _sphere_overlaps(pos, 8):
                cf_entries = [e for e in unit.status_sources if e.get("spell") == "continual_flame"]
                if not cf_entries or any(e.get("slot", 2) <= 2 for e in cf_entries):
                    remove_status(unit, spell="continual_flame")
                    unit.conditions = [
                        c for c in unit.conditions
                        if c not in {"continual_flame", "continual_flame_covered"}
                    ]
                    self._push_log(
                        "spell",
                        actor=unit.name,
                        text=f"Darkness dispels Continual Flame on {unit.name}.",
                    )
            if "dancing_lights" in unit.conditions and _sphere_overlaps(pos, 2):
                if unit.concentrating_ability == "dancing_lights":
                    self._end_concentration(unit.id)
                else:
                    remove_status(unit, spell="dancing_lights")
                    unit.conditions = [c for c in unit.conditions if c != "dancing_lights"]
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Darkness dispels Dancing Lights on {unit.name}.",
                )
            if "flame_blade" in unit.conditions:
                meta_slot = unit.spell_modifiers.get("flame_blade", {}).get("effective_rank", 2)
                if meta_slot <= 2 and _sphere_overlaps(pos, 4):
                    if unit.concentrating_ability == "flame_blade":
                        self._end_concentration(unit.id)
                    else:
                        unit.conditions = [c for c in unit.conditions if c != "flame_blade"]
                    self._push_log(
                        "spell",
                        actor=unit.name,
                        text=f"Darkness dispels Flame Blade on {unit.name}.",
                    )
            if "starry_wisp" in unit.conditions and _sphere_overlaps(pos, 2):
                remove_status(unit, spell="starry_wisp")
                unit.conditions = [c for c in unit.conditions if c != "starry_wisp"]
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Darkness dispels Starry Wisp on {unit.name}.",
                )
            if "faerie_fire" in unit.conditions and _sphere_overlaps(pos, 2):
                for effect in list(unit.status_sources):
                    if effect.get("spell") == "faerie_fire" and effect.get("slot", 1) <= 2:
                        remove_status(unit, spell="faerie_fire", source=effect["source"])
                        self._push_log(
                            "spell",
                            actor=unit.name,
                            text=f"Darkness dispels Faerie Fire on {unit.name}.",
                        )

    def _resolve_wave_d_area(self: GameSession, caster: Unit, ability, aim: Vec2, candidates: list[Unit], action=None):
        """Darkness p122, rules/SRD_CC_v5.2.pdf."""
        from srd.metamagic import begin

        if aim not in self._wave_d_area_aim_tiles(caster, ability):
            raise ValueError("That area is no longer available.")
        cells = self._wave_d_area_shape(caster, ability, aim)
        if not cells:
            raise ValueError("No valid tiles in that area.")
        begin(self, caster, ability, targets=candidates)
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, [])
        caster.area_effects = [
            *[a for a in caster.area_effects if a.meta.get("non_concentration")],
            AreaEffect(
                id=new_id(),
                ability_id="darkness",
                source_id=caster.id,
                origin=aim,
                tiles=cells,
                slot_level=ability.slot_level,
            ),
        ]
        from game_botanical_scene_elapsed import register_source_area
        register_source_area(self, caster.area_effects[-1])
        self._dispel_light_in_darkness({(t.x, t.y) for t in cells})
        self._refresh_area_projection()
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} casts Darkness (15-ft-radius Sphere of magical Darkness).",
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
                asset="darkness",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=cells,
            ),
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Heat Metal burn helper
    # ------------------------------------------------------------------

    def _apply_heat_metal_burn(
        self: GameSession,
        caster: Unit,
        target: Unit,
        *,
        slot_level: int,
        item_kind: str,
        item_label: str,
        damage_type: str = "fire",
    ) -> int:
        """Roll Heat Metal Fire damage, then CON save or drop/Disadvantage (p140)."""
        dice = Dice(self.rng)
        count = max(2, slot_level)
        faces = self._maybe_empower(caster, dice.roll_faces(count, 8), 8)
        raw = self._cut_damage_roll(caster, dice, sum(faces), "Heat Metal")
        dealt = self._hurt(
            target,
            raw,
            dice,
            damage_type=damage_type,
            source=caster,
            spell="heat_metal",
        )
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"Heat Metal ({item_label}) deals {dealt} {damage_type.title()} damage to {target.name}.",
            damage=dealt,
            damage_faces=list(faces),
            attack_name="Heat Metal",
        )
        if dealt > 0 and target.hp > 0 and not target.dead:
            dc = unit_spell_save_dc(caster, "heat_metal")
            if item_kind == "weapon":
                saved = self._status_save(target, "CON", dc, source=caster)
                if not saved and not target.dropped_weapon:
                    target.dropped_weapon = True
                    target.dropped_weapon_at = Vec2(x=target.position.x, y=target.position.y)
                    self._push_log(
                        "spell",
                        actor=target.name,
                        text=f"{target.name} drops its red-hot {item_label}!",
                    )
                else:
                    self._add_status(
                        caster,
                        target,
                        "heat_metal_disadv",
                        ["heat_metal_disadv"],
                        rounds=1,
                        concentration=False,
                    )
                    self._push_log(
                        "spell",
                        actor=target.name,
                        text=f"{target.name} keeps holding {item_label} and has Disadvantage on attacks and ability checks until {caster.name}'s next turn.",
                    )
            else:
                # Armor cannot be dropped in 1 turn; Disadvantage applies until start of caster's next turn.
                self._add_status(
                    caster,
                    target,
                    "heat_metal_disadv",
                    ["heat_metal_disadv"],
                    rounds=1,
                    concentration=False,
                )
                self._push_log(
                    "spell",
                    actor=target.name,
                    text=f"{target.name} cannot doff its red-hot armor and has Disadvantage on attacks and ability checks until {caster.name}'s next turn.",
                )
        return dealt

    # ------------------------------------------------------------------
    # Wave D1 spell resolvers
    # ------------------------------------------------------------------

    def _resolve_wave_d_spell(self: GameSession, caster: Unit, ability, targets: list[Unit], action=None):
        from feature_choices import choose
        from srd.metamagic import begin

        spell = ability.id

        if spell == "darkvision":
            # Spell Descriptions → Darkvision p122, rules/SRD_CC_v5.2.pdf (no Concentration).
            target = targets[0]
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                target,
                "darkvision",
                ["darkvision"],
                rounds=ability.duration_rounds,
                concentration=False,
            )
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name} casts Darkvision on {target.name} (150-ft Darkvision for 8 hours).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="darkvision",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "heat_metal":
            # Spell Descriptions → Heat Metal p140, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            options = metal_options_for(target)
            if not options:
                raise ValueError(f"{target.name} is not holding or wearing a manufactured metal object.")
            if len(options) > 1:
                choice, _ = choose(
                    caster,
                    "heat_metal",
                    "Heat Metal",
                    f"Choose which metal object on {target.name} to heat red-hot.",
                    [DecisionOption(id=opt_id, label=opt_label) for opt_id, opt_label in options],
                )
                if choice not in {opt_id for opt_id, _ in options}:
                    self._disarm()
                    return self.to_state()
            else:
                choice = options[0][0]
            item_label = next(lbl for oid, lbl in options if oid == choice)
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            damage_type = caster.metamagic_cast.get("damage_type") or "fire"
            self._begin_concentration(caster, ability, [target])
            self._add_status(
                caster,
                target,
                "heat_metal",
                ["heat_metal"],
                rounds=ability.duration_rounds,
                concentration=True,
                slot=ability.slot_level,
                item_kind=choice,
                item_label=item_label,
                damage_type=damage_type,
            )
            if "heat_metal" not in caster.mastery_used:
                caster.mastery_used.append("heat_metal")
            dealt = self._apply_heat_metal_burn(
                caster,
                target,
                slot_level=ability.slot_level,
                item_kind=choice,
                item_label=item_label,
                damage_type=damage_type,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                damage=dealt,
                impact=ImpactSpec(
                    style="buff",
                    asset="heat_metal",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "heat_metal_burn":
            found = heat_metal_source_for_caster(caster, self.units.values())
            if found is None:
                raise ValueError("Heat Metal is not active.")
            target, effect = found
            if chebyshev_distance(
                (caster.position.x, caster.position.y),
                (target.position.x, target.position.y),
            ) > 12:
                raise ValueError("Heated metal target is beyond 60 feet.")
            if effect.get("item_kind") == "weapon" and target.dropped_weapon:
                raise ValueError(f"{target.name} dropped the heated weapon and is not holding it.")
            if self._check_sanctuary_spell(caster, ability, target):
                return self.to_state()
            self._spend_cast(caster, ability)
            if "heat_metal" not in caster.mastery_used:
                caster.mastery_used.append("heat_metal")
            dealt = self._apply_heat_metal_burn(
                caster,
                target,
                slot_level=int(effect.get("slot") or 2),
                item_kind=str(effect.get("item_kind") or "weapon"),
                item_label=str(effect.get("item_label") or "Metal"),
                damage_type=str(effect.get("damage_type") or "fire"),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                damage=dealt,
                impact=ImpactSpec(
                    style="buff",
                    asset="heat_metal",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "suggestion":
            # Spell Descriptions → Suggestion p166, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            if "deafened" in target.conditions or "silenced" in target.conditions or "silenced" in caster.conditions:
                raise ValueError(f"{target.name} cannot hear your suggestion.")
            choice, _ = choose(
                caster,
                "suggestion",
                "Suggestion",
                f"Choose a reasonable course of action to suggest to {target.name} (WIS save).",
                [DecisionOption(id=mid, label=mlabel) for mid, mlabel in SUGGESTION_MODES],
            )
            if choice not in {mid for mid, _ in SUGGESTION_MODES}:
                self._disarm()
                return self.to_state()
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            dc = unit_spell_save_dc(caster, "suggestion")
            immune = "charmed" in target.condition_immunities
            saved = immune or self._status_save(
                target, "WIS", dc, condition="charmed", source=caster
            )
            if immune:
                self._push_log(
                    "spell",
                    actor=target.name,
                    text=f"{target.name} is immune to Charmed and automatically resists Suggestion.",
                )
            if not saved:
                self._begin_concentration(caster, ability, [target])
                self._add_status(
                    caster,
                    target,
                    "suggestion",
                    ["charmed", "suggestion"],
                    rounds=ability.duration_rounds,
                    concentration=True,
                    mode=choice,
                )
                label_map = {
                    "retreat": "Retreat",
                    "stand_down": "Stand Down",
                    "drop_withdraw": "Drop & Withdraw",
                }
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=target.name,
                    text=f"{caster.name} casts Suggestion ({label_map[choice]}) on {target.name} — Charmed and compelled!",
                )
            else:
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=target.name,
                    text=f"{caster.name} casts Suggestion on {target.name}, who resists.",
                )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="miss" if saved else "hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="suggestion",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "jump":
            # Spell Descriptions → Jump p144, rules/SRD_CC_v5.2.pdf (no Concentration).
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            for target in targets:
                self._add_status(
                    caster,
                    target,
                    "jump",
                    ["jump"],
                    rounds=ability.duration_rounds,
                    concentration=False,
                )
            names = ", ".join(t.name for t in targets)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Jump on {names} (once/turn leap up to 30 ft for 10 ft movement).",
            )
            self._disarm()
            focus = targets[0]
            self._queue_ability_playback(
                caster,
                focus,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="jump",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=focus.position.x, y=focus.position.y),
                ),
            )
            return self.to_state()

        if spell == "levitate":
            # Spell Descriptions → Levitate p146, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            unwilling = target.controller != caster.controller
            saved = False
            if unwilling:
                dc = unit_spell_save_dc(caster, "levitate")
                saved = self._status_save(target, "CON", dc, source=caster)
            if not saved:
                self._begin_concentration(caster, ability, [target])
                self._add_status(
                    caster,
                    target,
                    "levitate",
                    ["levitate"],
                    rounds=ability.duration_rounds,
                    concentration=True,
                )
                target.flight_altitude_feet = 20
                target.hover_z = 2
                refresh_grapples(self.units.values())
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=target.name,
                    text=f"{caster.name} casts Levitate: {target.name} rises 20 feet aloft.",
                )
            else:
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=target.name,
                    text=f"{caster.name} casts Levitate on {target.name}, who resists.",
                )
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="miss" if saved else "hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="levitate",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "levitate_altitude":
            target = levitate_target_for_caster(caster, self.units.values())
            if target is None:
                raise ValueError("Levitate is not active.")
            if chebyshev_distance(
                (caster.position.x, caster.position.y),
                (target.position.x, target.position.y),
            ) > 12:
                raise ValueError("Levitated target is beyond 60 feet.")
            self._spend_cast(caster, ability)
            if target.id == caster.id and "levitate_altitude" not in caster.mastery_used:
                caster.mastery_used.append("levitate_altitude")
            if target.flight_altitude_feet > 0:
                target.flight_altitude_feet = 0
                target.hover_z = 0
                desc = "lowers to ground level (0 ft)"
            else:
                target.flight_altitude_feet = 20
                target.hover_z = 2
                desc = "rises 20 feet aloft"
            refresh_grapples(self.units.values())
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"Levitate: {target.name} {desc}.",
            )
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="levitate",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "spider_climb":
            # Spell Descriptions → Spider Climb p164, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, targets)
            for target in targets:
                self._add_status(
                    caster,
                    target,
                    "spider_climb",
                    ["spider_climb"],
                    rounds=ability.duration_rounds,
                    concentration=True,
                    slot=ability.slot_level,
                )
            names = ", ".join(t.name for t in targets)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Spider Climb on {names} (Climb Speed equal to Speed, hands free).",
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
                    asset="spider_climb",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=focus.position.x, y=focus.position.y),
                ),
            )
            return self.to_state()

        return None

    # ------------------------------------------------------------------
    # Jump Leap resolver (skips intermediate terrain/hazards; checks landing)
    # ------------------------------------------------------------------

    def _jump_leap_tiles(self: GameSession, caster: Unit) -> list[Vec2]:
        occupied = self._occupied(except_unit_id=caster.id)
        return jump_leap_tiles(
            caster,
            width=self.grid.width,
            height=self.grid.height,
            occupied=occupied,
            void_tiles=self.void_tiles,
            grid=self.grid,
        )

    def _resolve_jump_leap(self: GameSession, caster: Unit, ability, dest: Vec2):
        """Jump p144: spend 10 ft movement (2 squares) to leap up to 30 ft directly."""
        if "jump" not in caster.conditions:
            raise ValueError("Jump spell is not active.")
        if "jump_leap" in caster.mastery_used:
            raise ValueError("You have already used Jump leap this turn.")
        if caster.movement_remaining < 2.0:
            raise ValueError("Jump leap requires at least 10 feet of remaining movement.")
        valid = self._jump_leap_tiles(caster)
        if dest not in valid:
            raise ValueError("Choose an empty walkable tile within 30 feet.")
        prev_xy = (caster.position.x, caster.position.y)
        prev_cells = set(caster.occupied_cells())
        caster.movement_remaining = round(max(0.0, caster.movement_remaining - 2.0), 4)
        caster.moved_this_turn = True
        if "jump_leap" not in caster.mastery_used:
            caster.mastery_used.append("jump_leap")
        caster.facing = facing_toward(prev_xy, (dest.x, dest.y))
        caster.position.x = dest.x
        caster.position.y = dest.y
        # Landing cell hazards still apply (skipping intermediate cells!).
        self._web_enter(caster, prev_cells)
        self._wave_b_walk_step(caster, prev_xy, (dest.x, dest.y))
        self._wave_c_walk_step(caster, prev_xy, (dest.x, dest.y))
        refresh_grapples(self.units.values())
        self._sync_warding_bonds()
        self._refresh_area_projection()
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} leaps to ({dest.x}, {dest.y}) using Jump (10 ft movement spent).",
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="jump",
                origin=Vec2(x=prev_xy[0], y=prev_xy[1]),
                target=Vec2(x=dest.x, y=dest.y),
            ),
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Levitate gentle descent helper (0 fall damage)
    # ------------------------------------------------------------------

    def _restore_levitate(self: GameSession, unit: Unit) -> None:
        """Levitate p146: float gently to the ground with 0 fall damage when spell ends."""
        was_aloft = unit.flight_altitude_feet > 0 or unit.hover_z > 0
        unit.flight_altitude_feet = 0
        unit.hover_z = 0
        if was_aloft:
            self._push_log(
                "spell",
                actor=unit.name,
                text=f"{unit.name} floats gently to the ground as Levitate ends.",
            )

    # ------------------------------------------------------------------
    # Suggestion AI obedience (Retreat / Stand Down / Drop & Withdraw)
    # ------------------------------------------------------------------

    def _obey_suggestion(self: GameSession, hunter: Unit) -> bool:
        """Enforce Suggestion / Mass Suggestion on AI units during _plan_enemy_turn."""
        mass_meta = hunter.spell_modifiers.get("mass_suggestion")
        if (
            isinstance(mass_meta, dict)
            and mass_meta.get("status") == "active"
            and "charmed" in hunter.conditions
        ):
            from srd.spells_l4_l6.mass_suggestion import SUGGESTION_PRESETS

            sug_id = str(mass_meta.get("suggestion_id") or "lay_down_arms")
            preset = SUGGESTION_PRESETS.get(sug_id)
            preset_label = preset.label if preset is not None else sug_id.replace("_", " ").title()
            if sug_id in {"lay_down_arms", "dance_peacefully"} and not hunter.dropped_weapon:
                hunter.dropped_weapon = True
                hunter.dropped_weapon_at = Vec2(x=hunter.position.x, y=hunter.position.y)
            if sug_id in {"retreat_and_depart", "assist_villagers"}:
                heroes = self._living("player")
                blocked, no_stand, difficult = self._move_layers(hunter)
                start = (hunter.position.x, hunter.position.y)
                reachable = dijkstra_reachable(
                    self.grid,
                    start,
                    hunter.movement_remaining,
                    blocked,
                    no_stand=no_stand,
                    difficult=difficult,
                )
                if reachable and heroes:
                    best_cell, best_path = max(
                        reachable.items(),
                        key=lambda kv: (
                            min(chebyshev_distance(kv[0], (h.position.x, h.position.y)) for h in heroes),
                            -kv[1].cost,
                        ),
                    )
                    cur_min = min(chebyshev_distance(start, (h.position.x, h.position.y)) for h in heroes)
                    best_min = min(chebyshev_distance(best_cell, (h.position.x, h.position.y)) for h in heroes)
                    if best_min > cur_min:
                        prev_xy = start
                        for step in best_path.path[1:]:
                            prev_cells = set(hunter.occupied_cells())
                            hunter.facing = facing_toward(prev_xy, step)
                            hunter.position.x, hunter.position.y = step
                            self._web_enter(hunter, prev_cells)
                            self._wave_b_walk_step(hunter, prev_xy, step)
                            self._wave_c_walk_step(hunter, prev_xy, step)
                            prev_xy = step
                        hunter.movement_remaining = round(
                            max(0.0, hunter.movement_remaining - best_path.cost), 4
                        )
                        refresh_grapples(self.units.values())
                        self._refresh_area_projection()
                self._push_log(
                    "spell",
                    actor=hunter.name,
                    text=f"{hunter.name} obeys Mass Suggestion ({preset_label}) and withdraws.",
                )
            else:
                self._push_log(
                    "spell",
                    actor=hunter.name,
                    text=f"{hunter.name} obeys Mass Suggestion ({preset_label}) and holds back.",
                )
            return True

        effect = suggestion_effect(hunter)
        if effect is None:
            return False
        mode = str(effect.get("mode") or "stand_down")
        if mode == "stand_down":
            self._push_log(
                "spell",
                actor=hunter.name,
                text=f"{hunter.name} obeys Suggestion (Stand Down) and holds back.",
            )
            return True

        # Retreat or Drop & Withdraw: move away from living player heroes by safest reachable route.
        if mode == "drop_withdraw" and not hunter.dropped_weapon:
            hunter.dropped_weapon = True
            hunter.dropped_weapon_at = Vec2(x=hunter.position.x, y=hunter.position.y)

        heroes = self._living("player")
        blocked, no_stand, difficult = self._move_layers(hunter)
        start = (hunter.position.x, hunter.position.y)
        reachable = dijkstra_reachable(
            self.grid,
            start,
            hunter.movement_remaining,
            blocked,
            no_stand=no_stand,
            difficult=difficult,
        )
        if reachable and heroes:
            best_cell, best_path = max(
                reachable.items(),
                key=lambda kv: (
                    min(chebyshev_distance(kv[0], (h.position.x, h.position.y)) for h in heroes),
                    -kv[1].cost,
                ),
            )
            cur_min = min(chebyshev_distance(start, (h.position.x, h.position.y)) for h in heroes)
            best_min = min(chebyshev_distance(best_cell, (h.position.x, h.position.y)) for h in heroes)
            if best_min > cur_min:
                prev_xy = start
                for step in best_path.path[1:]:
                    prev_cells = set(hunter.occupied_cells())
                    hunter.facing = facing_toward(prev_xy, step)
                    hunter.position.x, hunter.position.y = step
                    self._web_enter(hunter, prev_cells)
                    self._wave_b_walk_step(hunter, prev_xy, step)
                    self._wave_c_walk_step(hunter, prev_xy, step)
                    prev_xy = step
                hunter.movement_remaining = round(
                    max(0.0, hunter.movement_remaining - best_path.cost), 4
                )
                refresh_grapples(self.units.values())
                self._refresh_area_projection()

        if mode == "drop_withdraw":
            remove_status(hunter, spell="suggestion", source=effect["source"])
            self._prune_status_concentration()
            self._push_log(
                "spell",
                actor=hunter.name,
                text=f"{hunter.name} obeys Suggestion (Drop & Withdraw), drops its weapon, and retreats (Suggestion ends).",
            )
        else:
            self._push_log(
                "spell",
                actor=hunter.name,
                text=f"{hunter.name} obeys Suggestion (Retreat) and withdraws.",
            )
        return True
