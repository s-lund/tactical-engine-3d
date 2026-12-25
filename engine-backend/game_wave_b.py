"""C2 Wave B spell resolvers, persistent hazards, and lifecycle hooks.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from los import has_los, occluder_cells
from models import AreaEffect, DecisionOption, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.status import active_sources, charmed_by, remove_status, sync_status
from srd.wave_b import (
    ENHANCE_ABILITIES,
    WAVE_B_AREAS,
    WAVE_B_FOLLOWUPS,
    WAVE_B_SPELLS,
    find_enlarged_anchor,
    gust_line_cells,
    in_silence_sphere,
    size_step,
    warding_bond_caster,
)

if TYPE_CHECKING:
    from game import GameSession


class WaveBMixin:
    # ------------------------------------------------------------------
    # Area aiming & shapes
    # ------------------------------------------------------------------

    def _wave_b_active_area(self: GameSession, caster: Unit, ability_id: str) -> AreaEffect | None:
        return next((a for a in caster.area_effects if a.ability_id == ability_id), None)

    def _wave_b_area_aim_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        origin = (caster.position.x, caster.position.y)
        if ability.id in {"gust_of_wind", "redirect_gust_of_wind"}:
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if (x, y) != origin
                and math.hypot(x - origin[0], y - origin[1]) <= 12 + 1e-9
                and (x, y) not in blockers
                and has_los(origin, (x, y), blockers)
            ]
        if ability.id == "flaming_sphere":
            occupied = {
                cell
                for u in self.units.values()
                if not u.dead
                for cell in u.occupied_cells()
            }
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if math.hypot(x - origin[0], y - origin[1]) <= ability.range_feet / 5.0 + 1e-9
                and (x, y) not in blockers
                and (x, y) not in occupied
                and (x, y) not in self.void_tiles
                and (origin == (x, y) or has_los(origin, (x, y), blockers))
            ]
        if ability.id == "move_flaming_sphere":
            area = self._wave_b_active_area(caster, "flaming_sphere")
            if area is None:
                return []
            sx, sy = area.origin.x, area.origin.y
            scenery_block = {
                cell
                for u in self.units.values()
                if not u.dead and u.controller == "scenery"
                for cell in u.occupied_cells()
            }
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if math.hypot(x - sx, y - sy) <= 6 + 1e-9
                and (x, y) not in scenery_block
                and (x, y) not in self.void_tiles
            ]
        if ability.id == "move_moonbeam":
            area = self._wave_b_active_area(caster, "moonbeam")
            if area is None:
                return []
            mx, my = area.origin.x, area.origin.y
            return [
                Vec2(x=x, y=y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if math.hypot(x - mx, y - my) <= 12 + 1e-9
                and (x, y) not in blockers
                and (x, y) not in self.void_tiles
            ]
        return [
            Vec2(x=x, y=y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if math.hypot(x - origin[0], y - origin[1]) <= ability.range_feet / 5.0 + 1e-9
            and (x, y) not in blockers
            and (origin == (x, y) or has_los(origin, (x, y), blockers))
        ]

    def _wave_b_area_shape(self: GameSession, caster: Unit, ability, aim: Vec2) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        if ability.id in {"flaming_sphere", "move_flaming_sphere"}:
            return [aim]
        if ability.id in {"gust_of_wind", "redirect_gust_of_wind"}:
            return gust_line_cells(
                (caster.position.x, caster.position.y),
                (aim.x, aim.y),
                width=self.grid.width,
                height=self.grid.height,
                blockers=blockers,
            )
        radius = 1 if ability.id in {"moonbeam", "move_moonbeam"} else 4
        center = (aim.x, aim.y)
        cells: list[Vec2] = []
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                if math.hypot(x - aim.x, y - aim.y) <= radius + 1e-9:
                    if (x, y) in blockers:
                        continue
                    if ability.id == "spike_growth" and (x, y) in self.void_tiles:
                        continue
                    if center == (x, y) or has_los(center, (x, y), blockers):
                        cells.append(Vec2(x=x, y=y))
        return cells

    # ------------------------------------------------------------------
    # Non-area Wave B spells (Warding Bond, Pass without Trace,
    # Enhance Ability, Enlarge/Reduce)
    # ------------------------------------------------------------------

    def _resolve_wave_b_spell(self: GameSession, caster: Unit, ability, targets: list[Unit], action=None):
        from feature_choices import choose
        from srd.metamagic import begin

        spell = ability.id
        target = targets[0]

        if spell == "warding_bond":
            # Spell Descriptions → Warding Bond p173, rules/SRD_CC_v5.2.pdf.
            if target.id == caster.id:
                raise ValueError("Warding Bond must target another willing creature.")
            if target.controller != caster.controller:
                raise ValueError("Warding Bond requires a willing ally.")
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            # Ends if cast again on either connected creature.
            for u in self.units.values():
                if any(
                    e.get("spell") == "warding_bond"
                    and (e.get("source") in {caster.id, target.id} or u.id in {caster.id, target.id})
                    for e in u.status_sources
                ):
                    remove_status(u, spell="warding_bond")
            self._add_status(
                caster,
                target,
                "warding_bond",
                ["warding_bond"],
                rounds=ability.duration_rounds,
                concentration=False,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name} casts Warding Bond on {target.name} (+1 AC, +1 saves, Resistance to all damage).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="warding_bond",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "pass_without_trace":
            # Spell Descriptions → Pass without Trace p151, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            self._add_status(
                caster,
                caster,
                "pass_without_trace",
                ["pass_without_trace"],
                rounds=ability.duration_rounds,
                concentration=True,
            )
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} casts Pass without Trace (+10 Stealth within 30 ft).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="pass_without_trace",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "enhance_ability":
            # Spell Descriptions → Enhance Ability p127, rules/SRD_CC_v5.2.pdf.
            choices: dict[str, str] = {}
            options = [DecisionOption(id=ab, label=ab.title()) for ab in ENHANCE_ABILITIES]
            for recipient in targets:
                picked, _ = choose(
                    caster,
                    "enhance_ability",
                    f"Enhance Ability — {recipient.name}",
                    f"Choose an ability for {recipient.name} (Advantage on its ability checks). Skip cancels.",
                    options,
                )
                if picked == "skip":
                    self._disarm()
                    return self.to_state()
                choices[recipient.id] = picked
            begin(self, caster, ability, targets=targets)
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, targets)
            for recipient in targets:
                chosen_ab = choices[recipient.id]
                self._add_status(
                    caster,
                    recipient,
                    "enhance_ability",
                    ["enhance_ability"],
                    rounds=ability.duration_rounds,
                    concentration=True,
                    ability=chosen_ab,
                )
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=recipient.name,
                    text=f"{caster.name} casts Enhance Ability ({chosen_ab.title()}) on {recipient.name}.",
                )
            self._disarm()
            self._queue_ability_playback(
                caster,
                targets[0],
                ability=ability,
                outcome="hit",
                target_ids=[u.id for u in targets],
                impact=ImpactSpec(
                    style="buff",
                    asset="enhance_ability",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=targets[0].position.x, y=targets[0].position.y),
                ),
            )
            return self.to_state()

        if spell == "enlarge_reduce":
            # Spell Descriptions → Enlarge/Reduce p127, rules/SRD_CC_v5.2.pdf.
            if target.controller != caster.controller and charmed_by(caster, target):
                raise ValueError("Charmed creatures cannot harm their charmer.")
            picked, _ = choose(
                caster,
                "enlarge_reduce",
                f"Enlarge/Reduce — {target.name}",
                f"Choose whether to Enlarge or Reduce {target.name}. Skip cancels.",
                [
                    DecisionOption(id="enlarge", label="Enlarge (+1 size, STR Adv, +1d4 dmg)"),
                    DecisionOption(id="reduce", label="Reduce (-1 size, STR Disadv, -1d4 dmg)"),
                ],
            )
            if picked == "skip":
                self._disarm()
                return self.to_state()
            begin(self, caster, ability, targets=[target])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [target])
            unwilling = target.controller != caster.controller
            if unwilling and self._status_save(
                target,
                "CON",
                unit_spell_save_dc(caster, "enlarge_reduce"),
                source=caster,
                metamagic=caster.spell_modifiers.get("enlarge_reduce"),
            ):
                self._end_concentration(caster.id)
                self._push_log(
                    "spell",
                    actor=caster.name,
                    target=target.name,
                    text=f"{target.name} resists Enlarge/Reduce.",
                )
            else:
                self._apply_enlarge_reduce(caster, target, picked, ability.duration_rounds)
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="enlarge_reduce",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        raise ValueError(f"Unsupported Wave B spell: {spell}")

    # ------------------------------------------------------------------
    # Area Wave B spells & later-turn controls
    # ------------------------------------------------------------------

    def _resolve_wave_b_area(self: GameSession, caster: Unit, ability, aim: Vec2, candidates: list[Unit], action):
        from feature_choices import choose
        from game_botanical_scene_elapsed import register_source_area
        from runtime_ids import new_id
        from srd.metamagic import begin

        spell = ability.id
        if action.target_ids is not None or action.target_id is not None:
            raise ValueError("This area affects its occupants; individual targets cannot be selected.")
        if aim not in self._wave_b_area_aim_tiles(caster, ability):
            raise ValueError("Choose a valid tile in range.")
        cells = self._wave_b_area_shape(caster, ability, aim)
        if not cells:
            raise ValueError("Choose an area with valid ground cells.")

        if spell == "silence":
            # Spell Descriptions → Silence p162, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [])
            caster.area_effects = [
                *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                AreaEffect(
                    id=new_id(),
                    ability_id="silence",
                    source_id=caster.id,
                    origin=aim,
                    tiles=cells,
                    slot_level=ability.slot_level,
                ),
            ]
            register_source_area(self, caster.area_effects[-1])
            self._refresh_area_projection()
            self._push_log("spell", actor=caster.name, text=f"{caster.name} casts Silence.")
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="silence",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if spell == "spike_growth":
            # Spell Descriptions → Spike Growth p164, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [])
            caster.area_effects = [
                *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                AreaEffect(
                    id=new_id(),
                    ability_id="spike_growth",
                    source_id=caster.id,
                    origin=aim,
                    tiles=cells,
                    slot_level=ability.slot_level,
                ),
            ]
            register_source_area(self, caster.area_effects[-1])
            self._refresh_area_projection()
            self._push_log("spell", actor=caster.name, text=f"{caster.name} casts Spike Growth.")
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="spike_growth",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if spell == "calm_emotions":
            # Spell Descriptions → Calm Emotions p114, rules/SRD_CC_v5.2.pdf.
            from srd.w4_wards import effective_creature_type
            humanoids = [
                u for u in candidates
                if u.controller != "scenery" and effective_creature_type(u) == "humanoid" and not u.dead
            ]
            if not humanoids:
                raise ValueError("No Humanoid is inside the Calm Emotions sphere.")
            mode, _ = choose(
                caster,
                "calm_emotions",
                "Calm Emotions",
                "Choose the effect for Humanoids failing the Charisma save. Skip cancels.",
                [
                    DecisionOption(id="suppress", label="Suppress Charmed & Frightened (+Immunity)"),
                    DecisionOption(id="indifferent", label="Make Hostile Humanoids Indifferent"),
                ],
            )
            if mode == "skip":
                self._disarm()
                return self.to_state()
            begin(self, caster, ability, targets=humanoids)
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, humanoids)
            dc = unit_spell_save_dc(caster, "calm_emotions")
            affected: list[Unit] = []
            for target in humanoids:
                if mode == "indifferent" and target.controller == caster.controller:
                    continue
                if mode == "suppress" and target.controller == caster.controller:
                    failed = True  # Willing allies can accept suppression.
                else:
                    failed = not self._status_save(
                        target,
                        "CHA",
                        dc,
                        source=caster,
                        metamagic=caster.spell_modifiers.get("calm_emotions"),
                    )
                if failed:
                    cond = "calm_suppressed" if mode == "suppress" else "calm_indifferent"
                    self._add_status(
                        caster,
                        target,
                        "calm_emotions",
                        [cond],
                        rounds=ability.duration_rounds,
                        concentration=True,
                        mode=mode,
                    )
                    affected.append(target)
            if not affected:
                self._end_concentration(caster.id)
            else:
                caster.concentration_target_ids = [u.id for u in affected]
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Calm Emotions ({mode}): "
                    + (", ".join(u.name for u in affected) if affected else "no creature affected")
                    + "."
                ),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                humanoids[0],
                ability=ability,
                outcome="hit",
                target_ids=[u.id for u in humanoids],
                impact=ImpactSpec(
                    style="buff",
                    asset="calm_emotions",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if spell == "flaming_sphere":
            # Spell Descriptions → Flaming Sphere p132, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[])
            self._spend_cast(caster, ability)
            self._begin_concentration(caster, ability, [])
            caster.area_effects = [
                *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                AreaEffect(
                    id=new_id(),
                    ability_id="flaming_sphere",
                    source_id=caster.id,
                    origin=aim,
                    tiles=[aim],
                    slot_level=ability.slot_level,
                ),
            ]
            register_source_area(self, caster.area_effects[-1])
            self._ignite_webs([(aim.x, aim.y)], caster)
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} conjures a Flaming Sphere at ({aim.x}, {aim.y}).",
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
                    asset="flaming_sphere",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=[aim],
                ),
            )
            return self.to_state()

        if spell == "move_flaming_sphere":
            area = self._wave_b_active_area(caster, "flaming_sphere")
            if area is None:
                raise ValueError("No active Flaming Sphere to move.")
            occupant = next(
                (
                    u
                    for u in self.units.values()
                    if not u.dead
                    and u.controller != "scenery"
                    and (aim.x, aim.y) in u.occupied_cells()
                ),
                None,
            )
            if occupant is not None:
                if charmed_by(caster, occupant):
                    raise ValueError("Charmed creatures cannot harm their charmer.")
                park = self._flaming_sphere_park_tile(area.origin, aim)
                if park is None:
                    raise ValueError("No unoccupied space adjacent to that target within 30 ft.")
                caster.bonus_available = False
                area.origin = park
                area.tiles = [park]
                self._ignite_webs([(park.x, park.y), (aim.x, aim.y)], caster)
                self._refresh_area_projection()
                self._flaming_sphere_burn(caster, area, occupant, ram=True)
                self._disarm()
                self._recompute_reachable(caster)
                self._queue_ability_playback(
                    caster,
                    occupant,
                    ability=ability,
                    outcome="hit",
                    impact=ImpactSpec(
                        style="buff",
                        asset="flaming_sphere",
                        origin=park,
                        target=aim,
                        tiles=[park],
                    ),
                )
                return self.to_state()
            caster.bonus_available = False
            area.origin = aim
            area.tiles = [aim]
            self._ignite_webs([(aim.x, aim.y)], caster)
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} rolls Flaming Sphere to ({aim.x}, {aim.y}).",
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
                    asset="flaming_sphere",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=[aim],
                ),
            )
            return self.to_state()

        if spell in {"gust_of_wind", "redirect_gust_of_wind"}:
            # Spell Descriptions → Gust of Wind p138, rules/SRD_CC_v5.2.pdf.
            if any(charmed_by(caster, u) for u in candidates if u.id != caster.id):
                raise ValueError("Charmed creatures cannot harm their charmer.")
            if spell == "gust_of_wind":
                begin(self, caster, ability, targets=candidates)
                self._spend_cast(caster, ability)
                self._begin_concentration(caster, ability, [])
                area = AreaEffect(
                    id=new_id(),
                    ability_id="gust_of_wind",
                    source_id=caster.id,
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    tiles=cells,
                    slot_level=ability.slot_level,
                    meta={"aim": [aim.x, aim.y]},
                )
                caster.area_effects = [
                    *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                    area,
                ]
                register_source_area(self, caster.area_effects[-1])
            else:
                area = self._wave_b_active_area(caster, "gust_of_wind")
                if area is None:
                    raise ValueError("No active Gust of Wind to redirect.")
                caster.bonus_available = False
                area.origin = Vec2(x=caster.position.x, y=caster.position.y)
                area.tiles = cells
                area.meta = {"aim": [aim.x, aim.y]}
            self.disperse_fog([(t.x, t.y) for t in cells])
            self._gust_extinguish_flames(cells)
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Gust of Wind."
                    if spell == "gust_of_wind"
                    else f"{caster.name} redirects Gust of Wind."
                ),
            )
            for target in candidates:
                if target.controller != "scenery" and target.id != caster.id:
                    self._gust_push_creature(caster, area, target)
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="gust_of_wind",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        if spell in {"moonbeam", "move_moonbeam"}:
            # Spell Descriptions → Moonbeam p150, rules/SRD_CC_v5.2.pdf.
            if any(charmed_by(caster, u) for u in candidates if u.id != caster.id):
                raise ValueError("Charmed creatures cannot harm their charmer.")
            if spell == "moonbeam":
                begin(self, caster, ability, targets=candidates)
                self._spend_cast(caster, ability)
                self._begin_concentration(caster, ability, [])
                area = AreaEffect(
                    id=new_id(),
                    ability_id="moonbeam",
                    source_id=caster.id,
                    origin=aim,
                    tiles=cells,
                    slot_level=ability.slot_level,
                )
                caster.area_effects = [
                    *[a for a in caster.area_effects if a.meta.get("non_concentration")],
                    area,
                ]
                register_source_area(self, caster.area_effects[-1])
            else:
                area = self._wave_b_active_area(caster, "moonbeam")
                if area is None:
                    raise ValueError("No active Moonbeam to move.")
                if not caster.action_available:
                    raise ValueError("Moving Moonbeam requires your Action.")
                caster.action_available = False
                area.origin = aim
                area.tiles = cells
            self._refresh_area_projection()
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} calls down Moonbeam at ({aim.x}, {aim.y})."
                    if spell == "moonbeam"
                    else f"{caster.name} moves Moonbeam to ({aim.x}, {aim.y})."
                ),
            )
            for target in candidates:
                if target.controller != "scenery":
                    self._trigger_moonbeam(caster, area, target)
            self._disarm()
            self._recompute_reachable(caster)
            self._queue_ability_playback(
                caster,
                candidates[0] if candidates else caster,
                ability=ability,
                outcome="hit",
                target_ids=[u.id for u in candidates if u.controller != "scenery"],
                impact=ImpactSpec(
                    style="buff",
                    asset="moonbeam",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=aim,
                    tiles=cells,
                ),
            )
            return self.to_state()

        raise ValueError(f"Unsupported Wave B area: {spell}")

    # ------------------------------------------------------------------
    # Lifecycle, hazard, and condition hooks
    # ------------------------------------------------------------------

    def _apply_enlarge_reduce(self: GameSession, caster: Unit, target: Unit, mode: str, rounds: int) -> None:
        orig_size = target.size
        orig_w, orig_h = target.footprint_w, target.footprint_h
        orig_x, orig_y = target.position.x, target.position.y
        delta = 1 if mode == "enlarge" else -1
        new_size = size_step(orig_size, delta)
        target.size = new_size
        resized_footprint = False
        if mode == "enlarge" and orig_w == 1 and orig_h == 1 and new_size == "large":
            blocked = set(self.void_tiles) | {
                cell
                for other in self.units.values()
                if other.id != target.id
                and not other.dead
                for cell in other.occupied_cells()
            }
            anchor = find_enlarged_anchor(
                target,
                width=self.grid.width,
                height=self.grid.height,
                blocked_cells=blocked,
            )
            if anchor is not None:
                target.position = Vec3(x=anchor[0], y=anchor[1], z=target.position.z)
                target.footprint_w, target.footprint_h = 2, 2
                resized_footprint = True
        elif mode == "reduce" and (orig_w > 1 or orig_h > 1) and new_size in {"tiny", "small", "medium"}:
            target.footprint_w, target.footprint_h = 1, 1
            resized_footprint = True
        cond = "enlarged" if mode == "enlarge" else "reduced"
        self._add_status(
            caster,
            target,
            "enlarge_reduce",
            [cond],
            rounds=rounds,
            concentration=True,
            mode=mode,
            orig_size=orig_size,
            orig_w=orig_w,
            orig_h=orig_h,
            orig_x=orig_x,
            orig_y=orig_y,
            resized_footprint=resized_footprint,
        )
        self._push_log(
            "spell",
            actor=caster.name,
            target=target.name,
            text=(
                f"{caster.name} enlarges {target.name} ({new_size.title()}, STR Adv, +1d4 weapon damage)."
                if mode == "enlarge"
                else f"{caster.name} reduces {target.name} ({new_size.title()}, STR Disadv, -1d4 weapon damage)."
            ),
        )

    def _restore_enlarge_reduce(self: GameSession, unit: Unit) -> None:
        effects = [e for e in unit.status_sources if e.get("spell") == "enlarge_reduce"]
        if not effects:
            return
        eff = effects[-1]
        orig_size = eff.get("orig_size")
        if orig_size:
            unit.size = orig_size
        orig_w, orig_h = eff.get("orig_w"), eff.get("orig_h")
        if orig_w and orig_h and (unit.footprint_w != orig_w or unit.footprint_h != orig_h):
            if orig_w == 1 and orig_h == 1:
                unit.footprint_w, unit.footprint_h = 1, 1
            else:
                blocked = set(self.void_tiles) | {
                    cell
                    for other in self.units.values()
                    if other.id != unit.id
                    and not other.dead
                    for cell in other.occupied_cells()
                }
                anchor = find_enlarged_anchor(
                    unit,
                    width=self.grid.width,
                    height=self.grid.height,
                    blocked_cells=blocked,
                )
                if anchor is not None:
                    unit.position = Vec3(x=anchor[0], y=anchor[1], z=unit.position.z)
                    unit.footprint_w, unit.footprint_h = orig_w, orig_h

    def _sync_silence_units(self: GameSession) -> None:
        roster = list(self.units.values())
        for unit in roster:
            if unit.controller == "scenery" or unit.dead:
                continue
            inside = in_silence_sphere(unit, roster)
            has_entry = any(e.get("spell") == "silence" for e in unit.status_sources)
            if inside and not has_entry:
                unit.status_sources.append(
                    {
                        "spell": "silence",
                        "source": "silence_area",
                        "side": "neutral",
                        "conditions": ["deafened"],
                        "rounds": 100,
                        "dc": 0,
                    }
                )
                sync_status(unit)
            elif not inside and has_entry:
                remove_status(unit, spell="silence")

    def _sync_warding_bonds(self: GameSession) -> None:
        roster = list(self.units.values())
        for unit in roster:
            if not any(e.get("spell") == "warding_bond" for e in unit.status_sources):
                continue
            if warding_bond_caster(unit, roster) is None:
                remove_status(unit, spell="warding_bond")
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Warding Bond on {unit.name} ends (caster out of 60-ft range or at 0 HP).",
                )

    def _warding_bond_transfer(self: GameSession, unit: Unit, amount: int, dice: Dice) -> None:
        if amount <= 0 or getattr(self, "_in_warding_transfer", False):
            return
        caster = warding_bond_caster(unit, self.units.values())
        if caster is None or caster.id == unit.id:
            return
        # Warding Bond p173: each time the target takes damage, caster takes the same amount.
        self._in_warding_transfer = True
        try:
            dealt = self._hurt(
                caster,
                amount,
                dice,
                damage_type="",
                source=None,
            )
        finally:
            self._in_warding_transfer = False
        self._push_log(
            "damage",
            actor=unit.name,
            target=caster.name,
            text=f"Warding Bond transfers {dealt} damage to {caster.name}.",
            damage=dealt,
        )
        self._sync_warding_bonds()

    def _calm_emotions_witness_damage(self: GameSession, damaged: Unit, amount: int) -> None:
        if amount <= 0 or damaged.controller == "scenery":
            return
        for unit in self.units.values():
            if unit.controller != damaged.controller:
                continue
            if any(
                e.get("spell") == "calm_emotions" and e.get("mode") == "indifferent"
                for e in unit.status_sources
            ):
                remove_status(unit, spell="calm_emotions")
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Calm Emotions indifference ends on {unit.name} after witnessing damage.",
                )

    def _flaming_sphere_park_tile(self: GameSession, sphere_pos: Vec2, target_pos: Vec2) -> Vec2 | None:
        occupied = {
            cell
            for u in self.units.values()
            if not u.dead
            for cell in u.occupied_cells()
        }
        best: tuple[float, int, int, int] | None = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                px, py = target_pos.x + dx, target_pos.y + dy
                if not (0 <= px < self.grid.width and 0 <= py < self.grid.height):
                    continue
                if (px, py) in self.void_tiles:
                    continue
                if (px, py) != (sphere_pos.x, sphere_pos.y) and (px, py) in occupied:
                    continue
                move_dist = math.hypot(px - sphere_pos.x, py - sphere_pos.y)
                if move_dist > 6 + 1e-9:
                    continue
                key = (move_dist, abs(px - sphere_pos.x) + abs(py - sphere_pos.y), px, py)
                if best is None or key < best:
                    best = key
        return Vec2(x=best[2], y=best[3]) if best is not None else None

    def _flaming_sphere_burn(
        self: GameSession,
        caster: Unit,
        area: AreaEffect,
        target: Unit,
        *,
        ram: bool = False,
    ) -> None:
        if target.dead or target.controller == "scenery":
            return
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, "flaming_sphere")
        saved = self._status_save(
            target,
            "DEX",
            dc,
            source=caster,
            metamagic=caster.spell_modifiers.get("flaming_sphere"),
        )
        faces = self._maybe_empower(caster, dice.roll_faces(area.slot_level, 6), 6)
        raw = self._cut_damage_roll(caster, dice, sum(faces), "Flaming Sphere")
        dmg = raw // 2 if saved else raw
        dealt = self._hurt(
            target,
            dmg,
            dice,
            damage_type="fire",
            source=caster,
            spell="flaming_sphere",
        )
        verb = "rams" if ram else "scorches"
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"Flaming Sphere {verb} {target.name} for {dealt} Fire damage.",
            damage=dealt,
        )

    def _gust_extinguish_flames(self: GameSession, cells: list[Vec2]) -> None:
        area_set = {(t.x, t.y) for t in cells}
        for unit in self.units.values():
            if unit.dead or not unit.carried_light or not unit.carried_light.get("lit"):
                continue
            if not area_set.intersection(unit.occupied_cells()):
                continue
            kind = str(unit.carried_light.get("kind") or "").lower()
            if kind in {"torch", "candle"}:
                unit.carried_light["lit"] = False
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Gust of Wind extinguishes {unit.name}'s {kind}.",
                )
            elif kind in {"lamp", "hooded_lantern", "lantern"} and self.rng.randint(1, 2) == 1:
                unit.carried_light["lit"] = False
                self._push_log(
                    "spell",
                    actor=unit.name,
                    text=f"Gust of Wind extinguishes {unit.name}'s {kind.replace('_', ' ')}.",
                )

    def _gust_push_creature(self: GameSession, caster: Unit, area: AreaEffect, target: Unit) -> None:
        if target.dead or target.controller == "scenery":
            return
        dc = unit_spell_save_dc(caster, "gust_of_wind")
        if self._status_save(
            target,
            "STR",
            dc,
            source=caster,
            metamagic=caster.spell_modifiers.get("gust_of_wind"),
        ):
            return
        aim_pair = area.meta.get("aim") or [target.position.x, target.position.y]
        dx = aim_pair[0] - area.origin.x
        dy = aim_pair[1] - area.origin.y
        step_x = 0 if dx == 0 else (1 if dx > 0 else -1)
        step_y = 0 if dy == 0 else (1 if dy > 0 else -1)
        if step_x == 0 and step_y == 0:
            return
        occupied = {
            cell
            for other in self.units.values()
            if other.id != target.id
            and not other.dead
            for cell in other.occupied_cells()
        }
        pushed = 0
        for _ in range(3):
            nx, ny = target.position.x + step_x, target.position.y + step_y
            next_cells = {
                (nx + fx, ny + fy)
                for fx in range(target.footprint_w)
                for fy in range(target.footprint_h)
            }
            if any(
                not (0 <= cx < self.grid.width and 0 <= cy < self.grid.height)
                or (cx, cy) in self.void_tiles
                or (cx, cy) in occupied
                for cx, cy in next_cells
            ):
                break
            prev_xy = (target.position.x, target.position.y)
            prev_cells = set(target.occupied_cells())
            target.position = Vec3(x=nx, y=ny, z=target.position.z)
            pushed += 1
            self._web_enter(target, prev_cells)
            self._wave_b_walk_step(target, prev_xy, (nx, ny))
            self._wave_c_walk_step(target, prev_xy, (nx, ny))
            if target.hp <= 0:
                break
        if pushed:
            from srd.grapple import refresh_grapples
            refresh_grapples(self.units.values())
            self._sync_warding_bonds()
            self._sync_silence_units()
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"Gust of Wind pushes {target.name} {pushed * 5} ft away.",
            )

    def _trigger_moonbeam(self: GameSession, caster: Unit, area: AreaEffect, target: Unit) -> None:
        if target.dead or target.controller == "scenery":
            return
        # Moonbeam p150: a creature makes this save only once per turn.
        if area.triggered.get(target.id) == self.web_turn_serial:
            return
        area.triggered[target.id] = self.web_turn_serial
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, "moonbeam")
        saved = self._status_save(
            target,
            "CON",
            dc,
            source=caster,
            metamagic=caster.spell_modifiers.get("moonbeam"),
        )
        faces = self._maybe_empower(caster, dice.roll_faces(area.slot_level, 10), 10)
        raw = self._cut_damage_roll(caster, dice, sum(faces), "Moonbeam")
        dmg = raw // 2 if saved else raw
        dealt = self._hurt(
            target,
            dmg,
            dice,
            damage_type="radiant",
            source=caster,
            spell="moonbeam",
        )
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=f"Moonbeam deals {dealt} Radiant damage to {target.name}.",
            damage=dealt,
        )
        if not saved and "wild_shape" in target.conditions and not target.dead:
            self._leave_wild_shape(target)
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"Moonbeam forces {target.name} back to their true form.",
            )

    def _wave_b_walk_step(
        self: GameSession,
        unit: Unit,
        prev_xy: tuple[int, int],
        next_xy: tuple[int, int],
        *,
        planning: bool = False,
    ) -> None:
        if planning or unit.dead or unit.controller == "scenery":
            return
        prev_cells = {
            (prev_xy[0] + fx, prev_xy[1] + fy)
            for fx in range(unit.footprint_w)
            for fy in range(unit.footprint_h)
        }
        next_cells = {
            (next_xy[0] + fx, next_xy[1] + fy)
            for fx in range(unit.footprint_w)
            for fy in range(unit.footprint_h)
        }
        dice = Dice(self.rng)
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                area_cells = {(t.x, t.y) for t in area.tiles}
                if area.ability_id == "spike_growth" and next_cells.intersection(area_cells):
                    # Spike Growth p164: 2d4 Piercing per 5 feet traveled into or within area.
                    dmg = dice.roll(2, 4)
                    dealt = self._hurt(
                        unit,
                        dmg,
                        dice,
                        damage_type="piercing",
                        source=source,
                        spell="spike_growth",
                    )
                    self._push_log(
                        "damage",
                        actor=source.name,
                        target=unit.name,
                        text=f"Spike Growth deals {dealt} Piercing damage to {unit.name}.",
                        damage=dealt,
                    )
                    if unit.hp <= 0:
                        return
                elif (
                    area.ability_id == "moonbeam"
                    and next_cells.intersection(area_cells)
                    and not prev_cells.intersection(area_cells)
                ):
                    self._trigger_moonbeam(source, area, unit)
                    if unit.hp <= 0:
                        return

    def _wave_b_gust_extra_cost(self: GameSession, a: tuple[int, int], b: tuple[int, int]) -> int:
        """Gust of Wind p138: 2 ft per 1 ft when moving closer to caster inside Line."""
        for source in self.units.values():
            for area in source.area_effects:
                if area.ability_id != "gust_of_wind":
                    continue
                area_cells = {(t.x, t.y) for t in area.tiles}
                if a not in area_cells:
                    continue
                ox, oy = area.origin.x, area.origin.y
                da = math.hypot(a[0] - ox, a[1] - oy)
                db = math.hypot(b[0] - ox, b[1] - oy)
                if db < da - 1e-6:
                    return 1
        return 0

    def _wave_b_end_turn(self: GameSession, unit: Unit) -> None:
        if unit.dead or unit.hp <= 0 or unit.controller == "scenery":
            return
        cells = set(unit.occupied_cells())
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                area_cells = {(t.x, t.y) for t in area.tiles}
                if area.ability_id == "flaming_sphere":
                    if any(
                        max(abs(cx - ax), abs(cy - ay)) <= 1
                        for cx, cy in cells
                        for ax, ay in area_cells
                    ):
                        self._flaming_sphere_burn(source, area, unit, ram=False)
                elif area.ability_id == "gust_of_wind":
                    if cells.intersection(area_cells):
                        self._gust_push_creature(source, area, unit)
                elif area.ability_id == "moonbeam":
                    if cells.intersection(area_cells):
                        self._trigger_moonbeam(source, area, unit)
                if unit.dead or unit.hp <= 0:
                    return
