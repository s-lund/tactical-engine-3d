"""Combat consumers for the 7 W4 exploration & tactical utility spells.

Canonical rules: Spell Descriptions (Light p. 144, Dancing Lights p. 121,
Detect Magic p. 123, Speak with Animals p. 164, Mage Hand p. 145, Knock p. 143,
Find Traps p. 131) and Rules Glossary → Influence (p. 184),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from los import has_los, occluder_cells
from models import AreaEffect, DecisionOption, ImpactSpec, Unit, Vec2
from runtime_ids import new_id
from srd.checks import check_bonus, resolve_skill_check, skill_label
from srd.dice import Dice
from srd.status import remove_status
from srd.w4_divination import (
    AUGURY_COMBAT_REASON,
    COMPREHEND_LANGUAGES_COMBAT_REASON,
    DETECT_EVIL_GOOD_EMPTY_REASON,
    DETECT_POISON_EMPTY_REASON,
    IDENTIFY_COMBAT_REASON,
    LOCATE_ANIMALS_PLANTS_COMBAT_REASON,
    LOCATE_OBJECT_COMBAT_REASON,
    combat_evil_good_findings,
    combat_poison_disease_findings,
)
from srd.w4_survival import (
    CONTINUAL_FLAME_GOLD_REASON,
    CONTINUAL_FLAME_LIT_REASON,
    CREATE_DESTROY_WATER_EMPTY_REASON,
    FLOATING_DISK_COMBAT_REASON,
    GENTLE_REPOSE_EMPTY_REASON,
    MENDING_COMBAT_REASON,
    PURIFY_FOOD_COMBAT_REASON,
    ROPE_TRICK_COMBAT_REASON,
    TEN_DAYS_ROUNDS,
    combat_exposed_flame_targets,
    combat_fog_targets,
    combat_gentle_repose_targets,
)
from srd.w4_wards import (
    ALARM_COMBAT_REASON,
    ARCANE_LOCK_COMBAT_REASON,
    MAGIC_MOUTH_COMBAT_REASON,
    TWENTY_FOUR_HOURS_ROUNDS,
    mask_choices_for,
)
from srd.w4_social import (
    ANIMAL_MESSENGER_COMBAT_REASON,
    DETECT_THOUGHTS_EMPTY_REASON,
    ENTHRALL_COMBAT_REASON,
    ILLUSORY_SCRIPT_COMBAT_REASON,
    MESSAGE_COMBAT_REASON,
    ZONE_OF_TRUTH_COMBAT_REASON,
    combat_thinking_findings,
)
from srd.w4_illusion import (
    DISGUISE_SELF_COMBAT_REASON,
    MINOR_ILLUSION_MODES,
    ONE_MINUTE_ROUNDS as ILLUSION_ONE_MINUTE_ROUNDS,
    SILENT_IMAGE_FORMS,
    minor_illusion_cells,
    silent_image_area_for,
    silent_image_cells,
)
from srd.w4_utility import (
    BEAST_PARLEY_INTEL,
    DANCING_LIGHTS_LIT_REASON,
    DETECT_MAGIC_EMPTY_REASON,
    FIND_TRAPS_COMBAT_REASON,
    KNOCK_COMBAT_REASON,
    LIGHT_LIT_REASON,
    MAGE_HAND_EMPTY_REASON,
    MAGE_HAND_MAX_WEIGHT_LB,
    SPEAK_ANIMALS_EMPTY_REASON,
    beast_parley_status,
    combat_magic_auras,
    combat_wild_beasts,
    dancing_lights_area_for,
    dancing_lights_cells,
    is_speak_with_animals_active,
    mage_hand_targets,
)

if TYPE_CHECKING:
    from game import GameSession


class W4UtilityMixin:
    def _has_darkness_area(self: GameSession) -> bool:
        return any(
            area.ability_id == "darkness"
            for unit in self.units.values()
            for area in unit.area_effects
        )

    def _w4_context_block(self: GameSession, unit: Unit, ability, units) -> str | None:
        """Return a truthful combat-context disabled reason if the W4 spell has no combat consumer here."""
        aid = ability.id
        if aid == "knock":
            return KNOCK_COMBAT_REASON
        if aid == "find_traps":
            return FIND_TRAPS_COMBAT_REASON
        if aid == "light":
            if not self.arena_dark and not self._has_darkness_area():
                return LIGHT_LIT_REASON
            return None
        if aid == "dancing_lights":
            if not self.arena_dark and not self._has_darkness_area():
                return DANCING_LIGHTS_LIT_REASON
            return None
        if aid == "move_dancing_lights":
            if dancing_lights_area_for(unit) is None:
                return "No active Dancing Lights to move."
            return None
        if aid == "detect_magic":
            if not combat_magic_auras(self, unit):
                return DETECT_MAGIC_EMPTY_REASON
            return None
        if aid == "mage_hand":
            if not mage_hand_targets(self, unit):
                return MAGE_HAND_EMPTY_REASON
            return None
        if aid == "speak_with_animals":
            if not combat_wild_beasts(units):
                return SPEAK_ANIMALS_EMPTY_REASON
            if is_speak_with_animals_active(unit):
                return "Speak with Animals is already active."
            return None
        if aid == "parley_beasts":
            ok, why = beast_parley_status(self, unit)
            return None if ok else why
        if aid == "detect_evil_and_good":
            if not combat_evil_good_findings(self, unit):
                return DETECT_EVIL_GOOD_EMPTY_REASON
            return None
        if aid == "detect_poison_and_disease":
            if not combat_poison_disease_findings(self, unit):
                return DETECT_POISON_EMPTY_REASON
            return None
        if aid == "identify":
            return IDENTIFY_COMBAT_REASON
        if aid == "comprehend_languages":
            return COMPREHEND_LANGUAGES_COMBAT_REASON
        if aid == "augury":
            return AUGURY_COMBAT_REASON
        if aid == "locate_object":
            return LOCATE_OBJECT_COMBAT_REASON
        if aid == "locate_animals_or_plants":
            return LOCATE_ANIMALS_PLANTS_COMBAT_REASON
        if aid == "mending":
            return MENDING_COMBAT_REASON
        if aid == "purify_food_and_drink":
            return PURIFY_FOOD_COMBAT_REASON
        if aid == "floating_disk":
            return FLOATING_DISK_COMBAT_REASON
        if aid == "rope_trick":
            return ROPE_TRICK_COMBAT_REASON
        if aid == "create_or_destroy_water":
            from srd.c5_slots import available_ranks

            ranks = available_ranks(unit, 1, ability_id="create_or_destroy_water")
            max_slot = max(ranks) if ranks else max(1, ability.slot_level)
            if not combat_fog_targets(self, unit, max_slot) and not combat_exposed_flame_targets(
                self, unit, max_slot
            ):
                return CREATE_DESTROY_WATER_EMPTY_REASON
            return None
        if aid == "continual_flame":
            if not self.arena_dark and not self._has_darkness_area():
                return CONTINUAL_FLAME_LIT_REASON
            if not getattr(self, "w4_continual_flame_purse_ok", True):
                return CONTINUAL_FLAME_GOLD_REASON
            return None
        if aid == "gentle_repose":
            if not combat_gentle_repose_targets(self, unit):
                return GENTLE_REPOSE_EMPTY_REASON
            return None
        if aid == "alarm":
            return ALARM_COMBAT_REASON
        if aid == "arcane_lock":
            return ARCANE_LOCK_COMBAT_REASON
        if aid == "magic_mouth":
            return MAGIC_MOUTH_COMBAT_REASON
        if aid == "message":
            return MESSAGE_COMBAT_REASON
        if aid == "illusory_script":
            return ILLUSORY_SCRIPT_COMBAT_REASON
        if aid == "detect_thoughts":
            if not combat_thinking_findings(self, unit):
                return DETECT_THOUGHTS_EMPTY_REASON
            return None
        if aid == "enthrall":
            return ENTHRALL_COMBAT_REASON
        if aid == "zone_of_truth":
            return ZONE_OF_TRUTH_COMBAT_REASON
        if aid == "animal_messenger":
            return ANIMAL_MESSENGER_COMBAT_REASON
        if aid == "disguise_self":
            return DISGUISE_SELF_COMBAT_REASON
        if aid == "move_silent_image":
            if silent_image_area_for(unit) is None:
                return "No active Silent Image to move."
            return None
        return None

    def _w4_area_aim_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        caster_pos = (caster.position.x, caster.position.y)
        max_caster = ability.range_feet // 5
        area = dancing_lights_area_for(caster) if ability.id == "move_dancing_lights" else None
        if ability.id == "move_dancing_lights" and area is None:
            return []
        if ability.id == "move_silent_image" and silent_image_area_for(caster) is None:
            return []
        area_origin = (area.origin.x, area.origin.y) if area is not None else None
        tiles: list[Vec2] = []
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                if (x, y) in blockers:
                    continue
                if max(abs(x - caster_pos[0]), abs(y - caster_pos[1])) > max_caster:
                    continue
                if area_origin is not None and max(abs(x - area_origin[0]), abs(y - area_origin[1])) > 12:
                    # SRD 5.2 p. 121: Bonus Action moves lights up to 60 ft (12 squares).
                    continue
                if (x, y) == caster_pos or has_los(caster_pos, (x, y), blockers):
                    tiles.append(Vec2(x=x, y=y))
        return tiles

    def _w4_area_shape(self: GameSession, caster: Unit, ability, aim: Vec2) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        if ability.id == "minor_illusion":
            return minor_illusion_cells(
                (aim.x, aim.y),
                width=self.grid.width,
                height=self.grid.height,
                blockers=blockers,
            )
        if ability.id in {"silent_image", "move_silent_image"}:
            return silent_image_cells(
                (aim.x, aim.y),
                width=self.grid.width,
                height=self.grid.height,
                blockers=blockers,
            )
        return dancing_lights_cells(
            (aim.x, aim.y),
            width=self.grid.width,
            height=self.grid.height,
            blockers=blockers,
        )

    def _w4_illusion_overlap_disbelief(self: GameSession, area: AreaEffect) -> list[str]:
        """SRD 5.2 pp. 149 & 162: physical interaction reveals visual illusions immediately."""
        if area.ability_id == "minor_illusion" and area.meta.get("mode") != "image":
            return []
        cells = {(t.x, t.y) for t in area.tiles}
        disbelieved = list(area.meta.get("disbelieved_by", []))
        newly: list[str] = []
        for unit in sorted(self.units.values(), key=lambda u: u.id):
            if unit.id == area.source_id or unit.controller == "scenery" or unit.dead or unit.hp <= 0:
                continue
            if unit.id in disbelieved:
                continue
            if cells.intersection(unit.occupied_cells()):
                disbelieved.append(unit.id)
                newly.append(unit.name)
        area.meta["disbelieved_by"] = disbelieved
        return newly

    def _w4_illusion_walk_step(
        self: GameSession,
        unit: Unit,
        next_xy: tuple[int, int],
        *,
        planning: bool = False,
    ) -> None:
        """Physical interaction when a creature steps into an illusory image (SRD pp. 149, 162)."""
        if planning or unit.controller == "scenery" or unit.dead or unit.hp <= 0:
            return
        changed = False
        unit_cells = set(unit.occupied_cells()) | {next_xy}
        for source in self.units.values():
            for area in source.area_effects:
                if area.ability_id != "silent_image" and not (
                    area.ability_id == "minor_illusion" and area.meta.get("mode") == "image"
                ):
                    continue
                if unit.id == area.source_id or unit.id in area.meta.get("disbelieved_by", []):
                    continue
                if unit_cells.intersection((t.x, t.y) for t in area.tiles):
                    disbelieved = list(area.meta.get("disbelieved_by", []))
                    disbelieved.append(unit.id)
                    area.meta["disbelieved_by"] = disbelieved
                    changed = True
                    label = "Silent Image" if area.ability_id == "silent_image" else "Minor Illusion"
                    self._push_log(
                        "spell",
                        actor=unit.name,
                        text=f"{unit.name} passes through {label}, revealing it to be an illusion.",
                    )
        if changed:
            self._refresh_area_projection()

    def _resolve_w4_area(self: GameSession, caster: Unit, ability, aim: Vec2, candidates: list[Unit], action=None):
        """Dancing Lights (p. 121), Minor Illusion (pp. 149–150), and Silent Image (p. 162)."""
        if aim not in self._w4_area_aim_tiles(caster, ability):
            raise ValueError("Choose a visible point in range.")
        cells = self._w4_area_shape(caster, ability, aim)
        if not cells:
            raise ValueError("Choose an area with open tiles.")

        if ability.id == "minor_illusion":
            from feature_choices import choose
            from srd.abilities import unit_spell_save_dc
            from srd.metamagic import begin

            dc = unit_spell_save_dc(caster, "minor_illusion")
            choice, _ = choose(
                caster,
                "minor_illusion",
                "Minor Illusion",
                f"Choose an illusory sound or 5-ft Cube image at ({aim.x}, {aim.y}) (Study Investigation DC {dc}).",
                [
                    DecisionOption(id=mode_id, label=mode_label)
                    for mode_id, mode_label, _ in MINOR_ILLUSION_MODES
                ],
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            mode_id = choice if choice in {"image", "sound"} else "image"
            entry = next(m for m in MINOR_ILLUSION_MODES if m[0] == mode_id)
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            # SRD 5.2 p. 149: recasting Minor Illusion replaces your prior Minor Illusion (no Concentration).
            caster.area_effects = [a for a in caster.area_effects if a.ability_id != "minor_illusion"]
            area = AreaEffect(
                id=new_id(),
                ability_id="minor_illusion",
                source_id=caster.id,
                origin=aim,
                tiles=cells,
                slot_level=0,
                meta={
                    "non_concentration": True,
                    "rounds_left": ILLUSION_ONE_MINUTE_ROUNDS,
                    "mode": mode_id,
                    "dc": dc,
                    "disbelieved_by": [],
                },
            )
            caster.area_effects.append(area)
            overlapped = self._w4_illusion_overlap_disbelief(area)
            self._refresh_area_projection()
            overlap_note = (
                f" ({', '.join(overlapped)} physically touches it and discerns the illusion.)"
                if overlapped
                else ""
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Minor Illusion ({entry[2]}) at ({aim.x}, {aim.y}) "
                    f"(1 min, no Concentration, Study Investigation DC {dc}).{overlap_note}"
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="sound" if mode_id == "sound" else "buff",
                    asset="minor_illusion",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if ability.id == "move_silent_image":
            area = silent_image_area_for(caster)
            if area is None:
                raise ValueError("No active Silent Image to move.")
            if not caster.action_available:
                raise ValueError("Action already spent.")
            self._consume_action(caster, magic=True)
            area.origin = aim
            area.tiles = cells
            overlapped = self._w4_illusion_overlap_disbelief(area)
            self._refresh_area_projection()
            overlap_note = (
                f" ({', '.join(overlapped)} physically touches it and sees through the image.)"
                if overlapped
                else ""
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} moves Silent Image (15-ft Cube) to ({aim.x}, {aim.y}).{overlap_note}",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="silent_image",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if ability.id == "silent_image":
            from feature_choices import choose
            from srd.abilities import unit_spell_save_dc
            from srd.metamagic import begin

            dc = unit_spell_save_dc(caster, "silent_image")
            choice, _ = choose(
                caster,
                "silent_image",
                "Silent Image",
                f"Choose a 15-ft Cube purely visual illusion at ({aim.x}, {aim.y}) (Study Investigation DC {dc}).",
                [
                    DecisionOption(id=form_id, label=form_label)
                    for form_id, form_label, _ in SILENT_IMAGE_FORMS
                ],
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            form_id = choice if any(f[0] == choice for f in SILENT_IMAGE_FORMS) else SILENT_IMAGE_FORMS[0][0]
            entry = next(f for f in SILENT_IMAGE_FORMS if f[0] == form_id)
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            area = AreaEffect(
                id=new_id(),
                ability_id="silent_image",
                source_id=caster.id,
                origin=aim,
                tiles=cells,
                slot_level=ability.slot_level,
                meta={
                    "form": form_id,
                    "form_label": entry[2],
                    "dc": dc,
                    "disbelieved_by": [],
                },
            )
            caster.area_effects = [
                *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                area,
            ]
            overlapped = self._w4_illusion_overlap_disbelief(area)
            self._refresh_area_projection()
            overlap_note = (
                f" ({', '.join(overlapped)} physically touches it and sees through the image.)"
                if overlapped
                else ""
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Silent Image ({entry[2]}, 15-ft Cube) at ({aim.x}, {aim.y}) "
                    f"(Concentration, 10 min, Study Investigation DC {dc}).{overlap_note}"
                ),
                attack_name=ability.label,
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
                    asset="silent_image",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()
        if ability.id == "move_dancing_lights":
            area = dancing_lights_area_for(caster)
            if area is None:
                raise ValueError("No active Dancing Lights to move.")
            if not caster.bonus_available:
                raise ValueError("Bonus Action already spent.")
            caster.bonus_available = False
            area.origin = aim
            area.tiles = cells
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} glides Dancing Lights to ({aim.x}, {aim.y}).",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="dancing_lights",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        # Dancing Lights cast (Action, Conc 10 rounds, Dim Light 10-ft radius)
        from srd.metamagic import begin

        begin(self, caster, ability, targets=[caster])
        self._spend_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        caster.area_effects = [
            *[a for a in caster.area_effects if a.meta.get("non_concentration")],
            AreaEffect(
                id=new_id(),
                ability_id="dancing_lights",
                source_id=caster.id,
                origin=aim,
                tiles=cells,
                slot_level=0,
            ),
        ]
        from game_botanical_scene_elapsed import register_source_area
        register_source_area(self, caster.area_effects[-1])
        self._refresh_area_projection()
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} casts Dancing Lights, shedding 10-ft Dim Light.",
            attack_name=ability.label,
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
                asset="dancing_lights",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=cells,
            ),
        )
        return self.to_state()

    def _resolve_w4_spell(self: GameSession, caster: Unit, ability, targets: list[Unit], action=None):
        """Combat resolvers for Light, Detect Magic, Mage Hand, Speak with Animals, and Parley with Beasts."""
        spell = ability.id
        if spell == "light":
            target = targets[0]
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[target])
            # SRD 5.2 p. 144: "The spell ends if you cast it again."
            for unit in self.units.values():
                remove_status(unit, spell="light", source=caster.id)
                if not any(e.get("spell") == "light" for e in unit.status_sources):
                    unit.conditions = [c for c in unit.conditions if c != "light"]
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                target,
                "light",
                ["light"],
                rounds=ability.duration_rounds or 600,
                slot=0,
            )
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Light on {target.name}'s gear "
                    "(20-ft Bright Light, 20-ft Dim Light, 1 hour)."
                ),
                attack_name=ability.label,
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
                    asset="light",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "detect_magic":
            findings = combat_magic_auras(self, caster)
            if not findings:
                raise ValueError(DETECT_MAGIC_EMPTY_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "detect_magic",
                ["detect_magic"],
                concentration=True,
                rounds=ability.duration_rounds or 100,
                slot=ability.slot_level,
            )
            summary = "; ".join(findings)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Detect Magic — {summary}",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="detect_magic",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "mage_hand":
            legal = {u.id: u for u in mage_hand_targets(self, caster)}
            target = targets[0]
            if target.id not in legal:
                raise ValueError("No dropped item (up to 10 lb) for that ally within 30 ft.")
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            recovered_name = target.attack_name or "weapon"
            if target.dropped_weapon:
                target.dropped_weapon = False
                target.dropped_weapon_at = None
            elif target.dropped_held_items:
                import gear

                for idx, held in enumerate(target.dropped_held_items):
                    if float(gear.WEIGHTS.get(held.item_id, 2.0)) <= MAGE_HAND_MAX_WEIGHT_LB:
                        recovered_name = gear.name(held.item_id)
                        target.dropped_held_items.pop(idx)
                        break
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name}'s Mage Hand retrieves {recovered_name} for {target.name}.",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="mage_hand",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "speak_with_animals":
            if not combat_wild_beasts(self.units.values()):
                raise ValueError(SPEAK_ANIMALS_EMPTY_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                caster,
                "speak_with_animals",
                ["speak_with_animals"],
                rounds=ability.duration_rounds or 100,
                slot=ability.slot_level,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Speak with Animals (10 minutes) and can now "
                    "parley with undamaged Beasts."
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="speak_with_animals",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "parley_beasts":
            return self._resolve_parley_beasts(caster, ability)

        if spell == "detect_evil_and_good":
            findings = combat_evil_good_findings(self, caster)
            if not findings:
                raise ValueError(DETECT_EVIL_GOOD_EMPTY_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "detect_evil_and_good",
                ["detect_evil_and_good"],
                concentration=True,
                rounds=ability.duration_rounds or 100,
                slot=ability.slot_level,
            )
            summary = "; ".join(findings)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Detect Evil and Good — {summary}.",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="detect_evil_and_good",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "detect_poison_and_disease":
            findings = combat_poison_disease_findings(self, caster)
            if not findings:
                raise ValueError(DETECT_POISON_EMPTY_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "detect_poison_and_disease",
                ["detect_poison_and_disease"],
                concentration=True,
                rounds=ability.duration_rounds or 100,
                slot=ability.slot_level,
            )
            summary = "; ".join(findings)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Detect Poison and Disease — {summary}.",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="detect_poison_and_disease",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "create_or_destroy_water":
            return self._resolve_create_or_destroy_water(caster, ability)

        if spell == "continual_flame":
            if not self.arena_dark and not self._has_darkness_area():
                raise ValueError(CONTINUAL_FLAME_LIT_REASON)
            if not getattr(self, "w4_continual_flame_purse_ok", True):
                raise ValueError(CONTINUAL_FLAME_GOLD_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            remove_status(caster, spell="continual_flame")
            caster.conditions = [
                c for c in caster.conditions if c not in {"continual_flame", "continual_flame_covered"}
            ]
            self._add_status(
                caster,
                caster,
                "continual_flame",
                ["continual_flame"],
                rounds=0,
                permanent=True,
                covered=False,
                slot=ability.slot_level,
            )
            self.w4_continual_flame_casts = getattr(self, "w4_continual_flame_casts", 0) + 1
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Continual Flame (consuming 50 gp of ruby dust) — "
                    "an eternal, heatless flame sheds Bright Light 20 ft and Dim Light 20 ft farther."
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="continual_flame",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "gentle_repose":
            corpses = combat_gentle_repose_targets(self, caster)
            if not corpses:
                raise ValueError(GENTLE_REPOSE_EMPTY_REASON)
            chosen_corpse = corpses[0]
            if len(corpses) > 1:
                from feature_choices import choose

                choice, _ = choose(
                    caster,
                    "gentle_repose",
                    "Gentle Repose",
                    "Choose a corpse within Touch range (5 ft) to preserve for 10 days.",
                    [
                        DecisionOption(id=c.id, label=f"Preserve {c.name}'s remains")
                        for c in corpses
                    ],
                )
                if choice == "skip":
                    self._disarm()
                    return self.to_state()
                picked = self.units.get(choice)
                if picked is None or not picked.dead:
                    raise ValueError(GENTLE_REPOSE_EMPTY_REASON)
                chosen_corpse = picked
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[chosen_corpse])
            self._spend_cast(caster, ability)
            self._add_status(
                caster,
                chosen_corpse,
                "gentle_repose",
                ["gentle_repose"],
                rounds=TEN_DAYS_ROUNDS,
                slot=ability.slot_level,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Gentle Repose on {chosen_corpse.name}'s remains "
                    "(2 cp consumed): protected from decay and becoming Undead for 10 days; "
                    "raise-dead time limit paused."
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                chosen_corpse,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="gentle_repose",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=chosen_corpse.position.x, y=chosen_corpse.position.y),
                ),
            )
            return self.to_state()

        if spell == "arcanists_magic_aura":
            target = targets[0] if targets else caster
            choices = mask_choices_for(target)
            from feature_choices import choose

            chosen, _ = choose(
                caster,
                "arcanists_magic_aura",
                "Arcanist’s Magic Aura — Mask",
                (
                    f"Choose a creature type for {target.name} (24 hours; spells and "
                    "magical effects treat them as this type). Skip cancels."
                ),
                [DecisionOption(id=k, label=lbl) for k, lbl in choices],
            )
            if chosen == "skip":
                self._disarm()
                return self.to_state()
            valid_keys = {k for k, _ in choices}
            if chosen not in valid_keys:
                raise ValueError("Choose a valid masked creature type.")
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            remove_status(target, spell="arcanists_magic_aura")
            self._add_status(
                caster,
                target,
                "arcanists_magic_aura",
                ["arcanists_magic_aura"],
                rounds=TWENTY_FOUR_HOURS_ROUNDS,
                slot=ability.slot_level,
                mode="mask",
                masked_type=chosen,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Arcanist’s Magic Aura (Mask) on {target.name}: "
                    f"for 24 hours, spells and magical effects treat {target.name} as a {chosen.title()}."
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="arcanists_magic_aura",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "detect_thoughts":
            findings = combat_thinking_findings(self, caster)
            if not findings:
                raise ValueError(DETECT_THOUGHTS_EMPTY_REASON)
            from srd.metamagic import begin

            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "detect_thoughts",
                ["detect_thoughts"],
                concentration=True,
                rounds=ability.duration_rounds or 10,
                slot=ability.slot_level,
            )
            summary = "; ".join(findings)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Detect Thoughts — {summary}.",
                attack_name=ability.label,
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="detect_thoughts",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "elementalism":
            return self._resolve_elementalism(caster, ability)

        raise ValueError(f"Unsupported W4 combat spell: {spell}")

    def _resolve_elementalism(self: GameSession, caster: Unit, ability):
        """Spell Descriptions → Elementalism (p. 127), SRD 5.2.

        Beckon Fire lights unlit held torches within 30 ft (light only, never snuff),
        or resolves a harmless elemental display (air, earth, embers/smoke, mist, sculpt).
        """
        unlit_targets = [
            unit for unit, op in self._w4_fire_play_targets(caster, ability.range_feet) if op == "ignite"
        ]
        ignite_target: Unit | None = None
        if unlit_targets:
            from feature_choices import choose

            options = [
                DecisionOption(
                    id=f"ignite:{unit.id}",
                    label=f"Beckon Fire — Light {unit.name}'s Torch",
                )
                for unit in unlit_targets
            ]
            options.append(
                DecisionOption(
                    id="display",
                    label="Beckon Air / Earth / Water / Embers (harmless elemental effect)",
                )
            )
            choice, _ = choose(
                caster,
                "elementalism",
                "Elementalism",
                "Choose an Elementalism effect within 30 ft (SRD 5.2 p. 127).",
                options,
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            if choice.startswith("ignite:"):
                target_id = choice.removeprefix("ignite:")
                ignite_target = self.units.get(target_id)

        from srd.metamagic import begin

        begin(self, caster, ability, targets=[ignite_target or caster])
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)

        if ignite_target is not None:
            ignite_target.carried_light = {"item": "torch", "bright": 4, "total": 8}
            self.w4_torch_events.append((ignite_target.id, "ignite"))
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} lights {ignite_target.name}'s Torch with Elementalism (Beckon Fire).",
                attack_name=ability.label,
            )
            self._queue_ability_playback(
                caster,
                ignite_target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="elementalism",
                    origin=origin,
                    target=Vec2(x=ignite_target.position.x, y=ignite_target.position.y),
                ),
            )
            return self.to_state()

        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} calls a brief swirl of embers, cool mist, and dust with Elementalism.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="elementalism",
                origin=origin,
                target=origin,
            ),
        )
        return self.to_state()

    def _resolve_create_or_destroy_water(self: GameSession, caster: Unit, ability):
        """Spell Descriptions → Create or Destroy Water p. 121, SRD 5.2."""
        slot = max(1, ability.slot_level)
        cube_ft = 30 + 5 * (slot - 1)
        fogs = combat_fog_targets(self, caster, slot)
        flames = combat_exposed_flame_targets(self, caster, slot)
        if not fogs and not flames:
            raise ValueError(CREATE_DESTROY_WATER_EMPTY_REASON)

        mode = "destroy_fog" if fogs and not flames else ("extinguish_flames" if flames and not fogs else "")
        if not mode:
            from feature_choices import choose

            choice, _ = choose(
                caster,
                "create_or_destroy_water",
                "Create or Destroy Water",
                f"Choose a {cube_ft}-ft Cube effect within 30 ft.",
                [
                    DecisionOption(
                        id="destroy_fog",
                        label=f"Destroy Water — disperse Fog Cloud ({cube_ft}-ft Cube)",
                    ),
                    DecisionOption(
                        id="extinguish_flames",
                        label=f"Create Water — rain extinguishing exposed flames ({cube_ft}-ft Cube)",
                    ),
                ],
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            mode = choice

        from srd.metamagic import begin

        begin(self, caster, ability, targets=[caster])
        self._spend_cast(caster, ability)

        if mode == "destroy_fog":
            cleared_names: list[str] = []
            for owner, area in fogs:
                if area in owner.area_effects:
                    owner.area_effects.remove(area)
                    cleared_names.append(owner.name)
                if owner.concentrating_ability == "fog_cloud" and not any(
                    a.ability_id == "fog_cloud" for a in owner.area_effects
                ):
                    self._end_concentration(owner.id)
            self._refresh_area_projection()
            who = ", ".join(dict.fromkeys(cleared_names)) or "the arena"
            log_text = (
                f"{caster.name} casts Create or Destroy Water (Destroy Water, {cube_ft}-ft Cube) — "
                f"the fog ({who}) disperses instantly."
            )
        else:
            snuffed: list[str] = []
            for kind, target in flames:
                if kind == "burning_object":
                    target.object_burning = False
                    snuffed.append(target.name)
                elif kind == "lit_torch":
                    target.carried_light = {}
                    self.w4_torch_events.append((target.id, "snuff"))
                    snuffed.append(f"{target.name}'s Torch")
            self._refresh_area_projection()
            what = ", ".join(snuffed) or "exposed flames"
            log_text = (
                f"{caster.name} casts Create or Destroy Water (Create Water rain, {cube_ft}-ft Cube) — "
                f"extinguishes {what} (magical Continual Flame is unaffected)."
            )

        self._push_log(
            "spell",
            actor=caster.name,
            text=log_text,
            attack_name=ability.label,
        )
        self._disarm()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="create_or_destroy_water",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
            ),
        )
        return self.to_state()

    def _resolve_parley_beasts(self: GameSession, caster: Unit, ability):
        """Rules Glossary → Influence (p. 184) & Speak with Animals (p. 164), SRD 5.2."""
        ok, why = beast_parley_status(self, caster)
        if not ok:
            raise ValueError(why or "Cannot parley with Beasts right now.")
        offer_food = False
        if getattr(self, "w4_has_food", False):
            from feature_choices import choose

            choice, _ = choose(
                caster,
                "speak_with_animals",
                "Parley with Beasts",
                (
                    "Urge the wild Beasts to stand down (DC 15 Animal Handling or Persuasion). "
                    "Offer rations for Advantage on the check?"
                ),
                [
                    DecisionOption(id="food", label="Offer rations (Advantage)"),
                    DecisionOption(id="speak", label="Speak without rations"),
                ],
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            offer_food = choice == "food"

        self._consume_action(caster, magic=False)
        self.w4_beast_parley_attempted = True
        if offer_food:
            self.w4_food_offered = True

        # Pick the caster's higher Influence skill between Animal Handling and Persuasion.
        ah = check_bonus(caster, "animal_handling")
        pe = check_bonus(caster, "persuasion")
        skill = "animal_handling" if ah >= pe else "persuasion"
        result = resolve_skill_check(
            Dice(self.rng),
            caster,
            skill,
            dc=15,
            advantage=offer_food,
            roster=list(self.units.values()),
        )
        adv_note = " (with rations, Advantage)" if offer_food else ""
        if result.success:
            beasts = combat_wild_beasts(self.units.values())
            for beast in beasts:
                beast.surrendered = True
            self.combat_surrendered = True
            self.w4_beast_parley_won = True
            intel = BEAST_PARLEY_INTEL.get(
                self.arena_encounter_id or "",
                ["The beasts calm and withdraw peacefully, yielding the area."],
            )
            self.w4_beast_parley_notes = list(intel)
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} parleys with the Beasts{adv_note}: "
                    f"{skill_label(skill)} {result.d20}{result.modifier:+d} = {result.total} vs DC 15 — "
                    f"success! {' '.join(intel)}"
                ),
                attack_name=ability.label,
            )
            self._disarm()
            self._check_combat_over()
            return self.to_state()

        self._push_log(
            "spell",
            actor=caster.name,
            text=(
                f"{caster.name} tries to parley with the Beasts{adv_note}: "
                f"{skill_label(skill)} {result.d20}{result.modifier:+d} = {result.total} vs DC 15 — "
                "failure. The beasts bare their teeth and refuse to stand down."
            ),
            attack_name=ability.label,
        )
        self._disarm()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="miss",
            impact=ImpactSpec(
                style="buff",
                asset="speak_with_animals",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
            ),
        )
        return self.to_state()

    def _w4_fire_play_targets(
        self: GameSession, caster: Unit, range_feet: int
    ) -> list[tuple[Unit, str]]:
        """Allied units within range holding a Torch that can be lit or snuffed (Fire Play)."""
        max_sq = range_feet // 5
        caster_pos = (caster.position.x, caster.position.y)
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        held_ids = getattr(self, "w4_held_torch_ids", set())
        results: list[tuple[Unit, str]] = []
        for unit in sorted(self.units.values(), key=lambda u: (u.id != caster.id, u.id)):
            if unit.controller != caster.controller or unit.hp <= 0 or unit.dead:
                continue
            pos = (unit.position.x, unit.position.y)
            if max(abs(pos[0] - caster_pos[0]), abs(pos[1] - caster_pos[1])) > max_sq:
                continue
            if pos != caster_pos and not has_los(caster_pos, pos, blockers):
                continue
            if unit.carried_light.get("item") == "torch":
                results.append((unit, "snuff"))
            elif (
                not unit.carried_light
                and (
                    unit.id in held_ids
                    or unit.equipped_weapon_id == "torch"
                )
            ):
                results.append((unit, "ignite"))
        return results

    def _resolve_cantrip_fire_play(self: GameSession, caster: Unit, ability):
        """Spell Descriptions → Prestidigitation (p. 154) & Druidcraft (p. 126), SRD 5.2.

        Offers Fire Play (light or snuff a held torch within 10 ft / 30 ft) when a
        torch is held in range, or resolves a harmless sensory effect.
        """
        torch_targets = self._w4_fire_play_targets(caster, ability.range_feet)
        selected_op: tuple[Unit, str] | None = None
        if torch_targets:
            from feature_choices import choose

            options = [
                DecisionOption(
                    id=f"{op}:{unit.id}",
                    label=(
                        f"Light {unit.name}'s Torch (Fire Play)"
                        if op == "ignite"
                        else f"Snuff {unit.name}'s Torch (Fire Play)"
                    ),
                )
                for unit, op in torch_targets
            ]
            options.append(
                DecisionOption(
                    id="sensory",
                    label=(
                        "Harmless sensory trick"
                        if ability.id == "prestidigitation"
                        else "Harmless nature sign"
                    ),
                )
            )
            choice, _ = choose(
                caster,
                ability.id,
                ability.label,
                f"Choose an effect for {ability.label} (within {ability.range_feet} ft).",
                options,
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            if choice != "sensory" and ":" in choice:
                op, target_id = choice.split(":", 1)
                target_unit = self.units.get(target_id)
                if target_unit is not None and op in {"ignite", "snuff"}:
                    selected_op = (target_unit, op)

        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)

        if selected_op is not None:
            target_unit, op = selected_op
            if op == "ignite":
                target_unit.carried_light = {"item": "torch", "bright": 4, "total": 8}
                self.w4_torch_events.append((target_unit.id, "ignite"))
                verb_text = f"{caster.name} lights {target_unit.name}'s Torch with {ability.label} (Fire Play)."
            else:
                target_unit.carried_light = {}
                self.w4_torch_events.append((target_unit.id, "snuff"))
                verb_text = f"{caster.name} snuffs out {target_unit.name}'s Torch with {ability.label} (Fire Play)."
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=verb_text,
                attack_name=ability.label,
            )
            self._queue_ability_playback(
                caster,
                target_unit,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset=ability.id,
                    origin=origin,
                    target=Vec2(x=target_unit.position.x, y=target_unit.position.y),
                ),
            )
            return self.to_state()

        if ability.id == "prestidigitation":
            text = f"{caster.name} conjures a harmless shower of sparks with {ability.label}."
        else:
            text = f"{caster.name} whispers to nature spirits, sending a swirl of falling leaves with {ability.label}."
        self._push_log(
            "spell",
            actor=caster.name,
            text=text,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="sound",
                asset=ability.id,
                origin=origin,
                target=origin,
            ),
        )
        return self.to_state()
