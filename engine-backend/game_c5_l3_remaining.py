"""Combat resolvers, targeting previews, and lifecycle hooks for all 22 remaining L3 SRD 5.2 spells.

Canonical source: Spell Descriptions & Monsters, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

================================================================================
INTEGRATION HOOKS (3–5 lines for the integrator when wiring into core files):
================================================================================
1. `engine-backend/srd/abilities.py` (at bottom, next to `install_c5_l3_spells`):
       from srd.c5_l3_remaining import install_c5_l3_remaining_abilities
       install_c5_l3_remaining_abilities(ABILITIES, AbilityDef)
   And inside `can_cast(...)` before final return:
       from srd.c5_l3_remaining import L3_REMAINING_SPELLS, L3_REMAINING_FOLLOWUPS, l3_remaining_disabled_reason
       if ability.id in L3_REMAINING_SPELLS | L3_REMAINING_FOLLOWUPS or "gaseous_form" in caster.conditions or "melded_in_stone" in caster.conditions:
           rem_reason = l3_remaining_disabled_reason(caster, ability, units)
           if rem_reason is not None:
               return False, rem_reason, detail

2. `engine-backend/game.py`:
   - Mix `C5L3RemainingMixin` into `GameSession` (alongside `C5L3Mixin`).
   - In `_resolve_ability(...)`, right after `c5_l3 = self._resolve_c5_l3_ability(...)`:
       c5_l3_rem = self._resolve_c5_l3_remaining_ability(caster, ability, targets)
       if c5_l3_rem is not None:
           return c5_l3_rem
   - In `_walk_unit(...)` (next to `self._c5_l3_on_unit_moved(unit)`):
       self._c5_l3_rem_on_unit_moved(unit)
   - In `_end_concentration(caster_id)`:
       self._c5_l3_rem_end_concentration(caster_id, ability_id)

3. `engine-backend/game_status.py`:
   - In `_area_aim_tiles`, `_area_shape`, and `_cast_area`: check `L3_REMAINING_AREAS`
     using `self._c5_l3_rem_valid_area_origins`, `self._c5_l3_rem_area_preview`,
     and `self._resolve_c5_l3_remaining_ability(caster, ability, candidates, aim=aim)`.

4. `engine-backend/game_initiative.py`:
   - In turn start / turn end (next to `_c5_l3_turn_start` / `_c5_l3_turn_end`):
       self._c5_l3_rem_turn_start(unit)
       self._c5_l3_rem_turn_end(unit)
================================================================================
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import chebyshev_distance, facing_toward
from feature_choices import choose
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import unit_spell_save_dc
from srd.c5_l3_remaining import (
    ANIMATED_UNDEAD_KINDS,
    CONJURE_ANIMALS_FORMS,
    CURSE_CONDITIONS,
    L3_EXPLORATION_ONLY_COMBAT_REASONS,
    L3_REMAINING_AREAS,
    L3_REMAINING_FOLLOWUPS,
    L3_REMAINING_SPELLS,
    MAGIC_CIRCLE_TYPES,
    MAJOR_IMAGE_FORMS,
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    PLANT_TERRAIN_AREAS,
    TEN_MINUTES_ROUNDS,
    WIND_WALL_DISPERSABLE_AREAS,
    WIND_WALL_ORIENTATIONS,
    active_animated_undead,
    animated_reassert_count,
    animated_undead_count,
    conjure_animals_pack_cells,
    conjure_animals_threat_cells,
    conjure_animals_valid_origins,
    effective_slot_level,
    has_active_curse,
    l3_remaining_disabled_reason,
    magic_circle_cells,
    major_image_cells,
    make_animated_undead,
    plant_growth_cells,
    speak_with_plants_cells,
    spend_l3_plus_slot,
    wind_wall_blocks_projectile,
    wind_wall_cells,
)
from srd.c5_l3_spells import sphere_cells
from srd.dice import Dice, ability_modifier
from srd.saves import resolve_save
from srd.status import remove_status

if TYPE_CHECKING:
    from game import GameSession


class C5L3RemainingMixin:
    """Mixin on GameSession implementing combat mechanics for the 22 remaining L3 SRD 5.2 spells."""

    # ------------------------------------------------------------------
    # Slot-3..6 safe cast spend helper (pre-merge & post-merge c5-spine)
    # ------------------------------------------------------------------

    def _spend_l3_rem_cast(self: GameSession, caster: Unit, ability) -> int:
        """Consume action/bonus and expend a Level 3–6 slot; return the slot rank spent."""
        rank = effective_slot_level(ability, default_min=3)
        paid = getattr(ability, "paid_slot_level", None)
        spent_rank = spend_l3_plus_slot(caster, min_level=3, requested_rank=paid)
        if ability.cost == "bonus":
            caster.bonus_available = False
        elif ability.cost == "action":
            self._consume_action(caster, magic=True)
        caster.leveled_spell_this_turn = True
        if hasattr(self, "_spell_slot_turn"):
            from pydantic import ValidationError
            try:
                self._spell_slot_turn.record(caster.id, spent_rank)
            except ValidationError:
                # Pre-merge GameSession._spell_slot_turn accepts Literal[1,2,3]; clamp record safely.
                self._spell_slot_turn.record(caster.id, min(3, spent_rank))
        return max(rank, spent_rank)

    # ------------------------------------------------------------------
    # Area preview & valid origin helpers
    # ------------------------------------------------------------------

    def _c5_l3_rem_area_preview(
        self: GameSession, caster: Unit, ability, aim: Vec2
    ) -> tuple[list[tuple[int, int]], list[Unit]] | None:
        if ability.id not in L3_REMAINING_AREAS:
            return None
        pt = (aim.x, aim.y)
        if ability.id in {"conjure_animals", "move_conjure_animals"}:
            pack = conjure_animals_pack_cells(pt, self.grid)
            threat = set(conjure_animals_threat_cells(pack, self.grid))
            hits = [
                u for u in self.units.values()
                if u.id != caster.id and u.controller != caster.controller
                and u.controller != "scenery" and u.hp > 0 and not u.dead
                and threat & set(u.occupied_cells())
            ]
            return pack, hits
        if ability.id == "wind_wall":
            cells = wind_wall_cells(pt, "east_west", self.grid)
            cset = set(cells)
            hits = [
                u for u in self.units.values()
                if u.controller != "scenery" and u.hp > 0 and not u.dead
                and cset & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id == "plant_growth":
            cells = plant_growth_cells(pt, self.grid)
            return cells, []
        if ability.id == "animate_dead":
            return [pt], []
        if ability.id == "magic_circle":
            cells = magic_circle_cells(pt, self.grid)
            return cells, []
        if ability.id in {"major_image", "move_major_image"}:
            cells = major_image_cells(pt, self.grid)
            return cells, []
        return None

    def _c5_l3_rem_valid_area_origins(
        self: GameSession, caster: Unit, ability
    ) -> list[tuple[int, int]] | None:
        if ability.id not in L3_REMAINING_AREAS:
            return None
        origin = (caster.position.x, caster.position.y)
        occ = {
            c for u in self.units.values()
            if u.hp > 0 and not u.dead
            for c in u.occupied_cells()
        } | set(getattr(self, "void_tiles", set()))

        if ability.id == "conjure_animals":
            return conjure_animals_valid_origins(caster, self.grid, occ, range_squares=12)
        if ability.id == "move_conjure_animals":
            area = self._conjure_animals_area_for(caster)
            if area is None:
                return []
            anchor = (area.origin.x, area.origin.y)
            return conjure_animals_valid_origins(
                caster, self.grid, occ, anchor=anchor, range_squares=6
            )
        if ability.id == "animate_dead":
            return [
                (x, y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if chebyshev_distance(origin, (x, y)) <= 2
                and self.grid.is_walkable(x, y, occ)
            ]
        if ability.id == "magic_circle":
            return [
                (x, y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if chebyshev_distance(origin, (x, y)) <= 2
                and (x, y) not in set(getattr(self, "void_tiles", set()))
            ]
        reach = max(1, ability.range_feet // 5)
        return [
            (x, y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if chebyshev_distance(origin, (x, y)) <= reach
        ]

    # ------------------------------------------------------------------
    # Dispatch entry point
    # ------------------------------------------------------------------

    def _resolve_c5_l3_remaining_ability(
        self: GameSession,
        caster: Unit,
        ability,
        targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_l3_remaining_ability

        return dispatch_c5_l3_remaining_ability(self, caster, ability, targets, aim=aim)

    # ------------------------------------------------------------------
    # 1. Conjure Animals (SRD 5.2 pp. 117–118)
    # ------------------------------------------------------------------

    def _conjure_animals_area_for(self: GameSession, caster: Unit) -> AreaEffect | None:
        for area in caster.area_effects:
            if area.ability_id == "conjure_animals":
                return area
        return None

    def _resolve_conjure_animals(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose an unoccupied 2×2 space within 60 feet for Conjure Animals.")
        valid = self._c5_l3_rem_valid_area_origins(caster, ability) or []
        origin = (aim.x, aim.y)
        if origin not in valid:
            raise ValueError("That 2×2 space is occupied or beyond 60 feet.")
        choice, _ = choose(
            caster,
            "conjure_animals",
            "Conjure Animals",
            "Choose the spectral pack's animal form (Skip cancels before spending).",
            [DecisionOption(id=k, label=lbl) for k, lbl in CONJURE_ANIMALS_FORMS],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        form = choice if choice in dict(CONJURE_ANIMALS_FORMS) else "wolves"
        self._begin_concentration(caster, ability, [caster])
        rank = self._spend_l3_rem_cast(caster, ability)
        pack = conjure_animals_pack_cells(origin, self.grid)
        area = AreaEffect(
            id=f"conjure_animals:{caster.id}",
            ability_id="conjure_animals",
            source_id=caster.id,
            slot_level=rank,
            origin=Vec2(x=origin[0], y=origin[1]),
            tiles=[Vec2(x=x, y=y) for x, y in pack],
            meta={
                "form": form,
                "slot_level": rank,
                "rounds_left": TEN_MINUTES_ROUNDS,
                "hit_this_turn": [],
                "pack_moved_this_turn": False,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "conjure_animals"] + [area]
        if "move_conjure_animals" not in caster.granted_abilities:
            caster.granted_abilities.append("move_conjure_animals")
        self._sync_conjure_animals_str_aura(caster)
        self._disarm()
        self.show_deployment_zone = False
        dice_count = 3 + max(0, rank - 3)
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} conjures a Large pack of spectral {form} at ({origin[0]}, {origin[1]}) "
                f"({dice_count}d10 Slashing on failed DEX save within 10 ft)."
            ),
        )
        self._trigger_conjure_animals_area(caster, area)
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="conjure_animals",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=origin[0], y=origin[1]),
                tiles=[Vec2(x=x, y=y) for x, y in pack],
            ),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _resolve_move_conjure_animals(
        self: GameSession, caster: Unit, ability, aim: Vec2 | None
    ) -> GameState:
        area = self._conjure_animals_area_for(caster)
        if area is None or caster.concentrating_ability != "conjure_animals":
            raise ValueError("Conjure Animals is not active.")
        if aim is None:
            raise ValueError("Choose an unoccupied 2×2 space within 30 feet of the spectral pack.")
        valid = self._c5_l3_rem_valid_area_origins(caster, ability) or []
        dest = (aim.x, aim.y)
        if dest not in valid:
            raise ValueError("That 2×2 space is occupied or more than 30 feet from the pack.")
        pack = conjure_animals_pack_cells(dest, self.grid)
        area.origin = Vec2(x=dest[0], y=dest[1])
        area.tiles = [Vec2(x=x, y=y) for x, y in pack]
        area.meta["pack_moved_this_turn"] = True
        self._sync_conjure_animals_str_aura(caster)
        self._disarm()
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} directs the spectral pack to ({dest[0]}, {dest[1]}).",
        )
        self._trigger_conjure_animals_area(caster, area)
        self._refresh_area_projection()
        return self.to_state()

    def _trigger_conjure_animals_area(
        self: GameSession,
        caster: Unit,
        area: AreaEffect,
        *,
        only_unit: Unit | None = None,
    ) -> None:
        """Conjure Animals pp. 117–118: DEX save (1/turn) or 3d10 (+1d10/slot >3) Slashing; 0 on save."""
        pack_cells = [(t.x, t.y) for t in area.tiles]
        threat = set(conjure_animals_threat_cells(pack_cells, self.grid))
        hit_ids = list(area.meta.get("hit_this_turn", []))
        rank = max(3, int(area.meta.get("slot_level", 3)))
        dice_count = 3 + (rank - 3)
        dc = unit_spell_save_dc(caster, "conjure_animals")
        dice = Dice(self.rng)
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if (
                target is None
                or target.id == caster.id
                or target.controller == caster.controller
                or target.controller == "scenery"
                or target.hp <= 0
                or target.dead
                or target.id in hit_ids
                or self._c5_l3_rem_is_untargetable(target)
            ):
                continue
            if not (threat & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(
                dice,
                target=target,
                score=target.dexterity,
                dc=dc,
                ability="DEX",
                source=caster,
                units=self.units.values(),
            )
            if not save.success:
                raw = dice.roll(dice_count, 10)
                dealt = self._hurt(
                    target, raw, dice, damage_type="slashing", source=caster, spell="conjure_animals"
                )
                self._push_log(
                    "damage",
                    actor=caster.name,
                    target=target.name,
                    damage=dealt,
                    attack_name="Conjure Animals",
                    text=(
                        f"Conjure Animals: {target.name} fails DEX save ({save.total} vs DC {dc}) "
                        f"and takes {dealt} Slashing damage!"
                    ),
                )
            else:
                self._push_log(
                    "check",
                    actor=target.name,
                    attack_name="Conjure Animals",
                    text=f"Conjure Animals: {target.name} evades the spectral pack ({save.total} vs DC {dc}).",
                )
        area.meta["hit_this_turn"] = hit_ids

    def _sync_conjure_animals_str_aura(self: GameSession, caster: Unit) -> None:
        """Conjure Animals p. 117: caster has Advantage on STR saves while within 5 ft of pack."""
        area = self._conjure_animals_area_for(caster)
        near = False
        if area is not None and caster.hp > 0 and not caster.dead:
            pack = [(t.x, t.y) for t in area.tiles]
            if pack:
                c_cells = caster.occupied_cells()
                near = min(chebyshev_distance(c1, c2) for c1 in c_cells for c2 in pack) <= 1
        if near and "conjure_animals_str_adv" not in caster.conditions:
            caster.conditions.append("conjure_animals_str_adv")
        elif not near and "conjure_animals_str_adv" in caster.conditions:
            caster.conditions = [c for c in caster.conditions if c != "conjure_animals_str_adv"]

    # ------------------------------------------------------------------
    # 2. Wind Wall (SRD 5.2 p. 174)
    # ------------------------------------------------------------------

    def _resolve_wind_wall(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a point within 120 feet for Wind Wall.")
        choice, _ = choose(
            caster,
            "wind_wall",
            "Wind Wall",
            "Choose wall orientation for your 50-ft × 5-ft Wind Wall (Skip cancels before spending).",
            [DecisionOption(id=k, label=lbl) for k, lbl in WIND_WALL_ORIENTATIONS],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        orient = choice if choice in dict(WIND_WALL_ORIENTATIONS) else "east_west"
        cells = wind_wall_cells((aim.x, aim.y), orient, self.grid)
        self._begin_concentration(caster, ability, [caster])
        rank = self._spend_l3_rem_cast(caster, ability)
        area = AreaEffect(
            id=f"wind_wall:{caster.id}",
            ability_id="wind_wall",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={
                "orientation": orient,
                "rounds_left": ONE_MINUTE_ROUNDS,
                "blocks_projectiles": True,
                "blocks_small_flyers": True,
                "blocks_gaseous": True,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wind_wall"] + [area]
        cell_set = set(cells)
        # Disperse fog, smoke, and gas areas overlapping the wall (SRD p. 174).
        dispersed: list[str] = []
        for src in list(self.units.values()):
            for other_area in list(src.area_effects):
                if other_area.ability_id in WIND_WALL_DISPERSABLE_AREAS:
                    if cell_set & {(t.x, t.y) for t in other_area.tiles}:
                        dispersed.append(other_area.ability_id.replace("_", " ").title())
                        if src.concentrating_ability == other_area.ability_id:
                            self._end_concentration(src.id)
                        else:
                            src.area_effects = [a for a in src.area_effects if a.id != other_area.id]
        # Initial STR save: 4d8 Bludgeoning, half on success (SRD p. 174).
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, "wind_wall")
        raw = dice.roll(4, 8)
        targets = [
            u for u in self.units.values()
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and not self._c5_l3_rem_is_untargetable(u)
            and cell_set & set(u.occupied_cells())
        ]
        self._disarm()
        self.show_deployment_zone = False
        disp_note = f" Disperses {', '.join(dispersed)}!" if dispersed else ""
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} raises a roaring {ability.label} ({orient.replace('_', ' ')}; 4d8 = {raw} Bludgeoning).{disp_note}",
        )
        for target in targets:
            save = resolve_save(
                dice,
                target=target,
                score=target.strength,
                dc=dc,
                ability="STR",
                source=caster,
                units=self.units.values(),
            )
            dmg = raw // 2 if save.success else raw
            dealt = self._hurt(target, dmg, dice, damage_type="bludgeoning", source=caster, spell="wind_wall")
            note = "saves for half" if save.success else "fails STR save"
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                damage=dealt,
                attack_name=ability.label,
                text=f"Wind Wall: {target.name} {note} ({save.total} vs DC {dc}) and takes {dealt} Bludgeoning damage.",
            )
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster,
            targets[0] if targets else caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="wind_wall",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[t.id for t in targets],
        )
        return self.to_state()

    def _c5_l3_rem_wind_wall_deflects(
        self: GameSession,
        attacker: Unit,
        target: Unit,
        *,
        is_ordinary_projectile: bool = True,
        is_boulder_or_siege: bool = False,
    ) -> bool:
        """Wind Wall p. 174: ordinary arrows/bolts crossing a Wind Wall miss automatically."""
        if not is_ordinary_projectile or is_boulder_or_siege:
            return False
        a_xy = (attacker.position.x, attacker.position.y)
        t_xy = (target.position.x, target.position.y)
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "wind_wall":
                    wcells = {(t.x, t.y) for t in area.tiles}
                    if wind_wall_blocks_projectile(a_xy, t_xy, wcells):
                        return True
        return False

    def _c5_l3_rem_wind_wall_blocks_unit(
        self: GameSession, unit: Unit, dest_xy: tuple[int, int]
    ) -> bool:
        """Wind Wall p. 174: Small-or-smaller flying creatures & gaseous creatures cannot pass through."""
        is_gaseous = "gaseous_form" in unit.conditions or "wind_walk" in unit.conditions
        is_small_flyer = (
            unit.size in {"tiny", "small"}
            and ("flying" in unit.conditions or unit.movement_mode == "flight")
        )
        if not (is_gaseous or is_small_flyer):
            return False
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "wind_wall" and dest_xy in {(t.x, t.y) for t in area.tiles}:
                    return True
        return False

    # ------------------------------------------------------------------
    # 3. Blink (SRD 5.2 pp. 113–114)
    # ------------------------------------------------------------------

    def _resolve_blink(self: GameSession, caster: Unit, ability) -> GameState:
        self._spend_l3_rem_cast(caster, ability)
        self._add_status(caster, caster, "blink", ["blink"], rounds=ONE_MINUTE_ROUNDS)
        caster.spell_modifiers["blink"] = {"active": True, "vanished": False}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Blink (1 min, no Concentration; roll 1d6 at end of each turn, 4–6 vanishes to Ethereal Plane).",
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="blink",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
            ),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _blink_return_space(self: GameSession, unit: Unit, anchor: tuple[int, int]) -> tuple[int, int]:
        """Find unoccupied space within 10 ft (2 sq) of anchor, else nearest unoccupied space (SRD p. 114)."""
        occ = {
            c for other in self.units.values()
            if other.id != unit.id and other.hp > 0 and not other.dead
            for c in other.occupied_cells()
        } | set(getattr(self, "void_tiles", set()))
        preferred = (unit.spell_modifiers.get("blink") or {}).get("preferred_return")
        if isinstance(preferred, (list, tuple)) and len(preferred) == 2:
            px, py = int(preferred[0]), int(preferred[1])
            if (
                chebyshev_distance(anchor, (px, py)) <= 2
                and self.grid.is_walkable(px, py, occ)
            ):
                return (px, py)
        if self.grid.is_walkable(anchor[0], anchor[1], occ):
            return anchor
        within_10 = [
            (x, y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if chebyshev_distance(anchor, (x, y)) <= 2 and self.grid.is_walkable(x, y, occ)
        ]
        if within_10:
            return min(within_10, key=lambda p: (chebyshev_distance(anchor, p), p[1], p[0]))
        all_open = [
            (x, y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if self.grid.is_walkable(x, y, occ)
        ]
        if all_open:
            return min(all_open, key=lambda p: (chebyshev_distance(anchor, p), p[1], p[0]))
        return anchor

    def _return_from_blink(self: GameSession, unit: Unit) -> None:
        if "ethereal_blink" not in unit.conditions:
            return
        meta = unit.spell_modifiers.get("blink") or {}
        raw_anchor = meta.get("vanished_from", [unit.position.x, unit.position.y])
        anchor = (int(raw_anchor[0]), int(raw_anchor[1]))
        dest = self._blink_return_space(unit, anchor)
        unit.conditions = [c for c in unit.conditions if c != "ethereal_blink"]
        unit.position = Vec3(x=dest[0], y=dest[1], z=unit.position.z)
        meta["vanished"] = False
        meta.pop("preferred_return", None)
        unit.spell_modifiers["blink"] = meta
        self._push_log(
            "buff",
            actor=unit.name,
            attack_name="Blink",
            text=f"{unit.name} shimmers back from the Ethereal Plane at ({dest[0]}, {dest[1]}).",
        )

    def _c5_l3_rem_is_untargetable(self: GameSession, unit: Unit) -> bool:
        """Return True if unit is on the Ethereal Plane (Blink) or merged into stone (Meld into Stone)."""
        return "ethereal_blink" in unit.conditions or "melded_in_stone" in unit.conditions

    # ------------------------------------------------------------------
    # 4. Plant Growth (SRD 5.2 p. 153)
    # ------------------------------------------------------------------

    def _resolve_plant_growth(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 150 feet for Plant Growth.")
        choice, _ = choose(
            caster,
            "plant_growth",
            "Plant Growth (Overgrowth)",
            "Choose areas to exclude from the 4×-movement overgrowth (Skip cancels before spending).",
            [
                DecisionOption(id="exclude_allies", label="Exclude allies' current spaces"),
                DecisionOption(id="exclude_caster", label="Exclude only your own space"),
                DecisionOption(id="no_exclusion", label="Overgrow entire 100-ft Sphere"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        excluded: set[tuple[int, int]] = set()
        if choice == "exclude_allies":
            for u in self.units.values():
                if u.controller == caster.controller and u.hp > 0 and not u.dead:
                    excluded.update(u.occupied_cells())
        elif choice == "exclude_caster":
            excluded.update(caster.occupied_cells())
        rank = self._spend_l3_rem_cast(caster, ability)
        cells = plant_growth_cells((aim.x, aim.y), self.grid, excluded=excluded)
        area = AreaEffect(
            id=f"plant_growth:{caster.id}:{aim.x}_{aim.y}",
            ability_id="plant_growth",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={
                "non_concentration": True,
                "rounds_left": 0,
                "overgrowth_4x": True,
                "excluded_tiles": [[x, y] for x, y in sorted(excluded)],
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "plant_growth"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        excl_note = f" (excluded {len(excluded)} safe tile{'s' if len(excluded) != 1 else ''})" if excluded else ""
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Plant Growth (Overgrowth): thick undergrowth costs 4 ft of movement per 1 ft{excl_note}.",
        )
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="plant_growth",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=[Vec2(x=x, y=y) for x, y in cells[:40]],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _c5_l3_rem_extra_move_cost(self: GameSession, unit: Unit, dest_xy: tuple[int, int]) -> int:
        """Plant Growth p. 153: 4 ft per 1 ft (+3 extra squares on top of base 1-square step)."""
        if "flying" in unit.conditions or unit.movement_mode == "flight" or "gaseous_form" in unit.conditions:
            return 0
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "plant_growth" and area.meta.get("overgrowth_4x"):
                    if dest_xy in {(t.x, t.y) for t in area.tiles}:
                        return 3
        return 0

    # ------------------------------------------------------------------
    # 5. Animate Dead & Command Undead (SRD 5.2 p. 108, pp. 322, 340)
    # ------------------------------------------------------------------

    def _resolve_animate_dead(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose an unoccupied space within 10 feet for Animate Dead.")
        valid = self._c5_l3_rem_valid_area_origins(caster, ability) or []
        origin = (aim.x, aim.y)
        if origin not in valid:
            raise ValueError("Choose an unoccupied space within 10 feet.")
        existing = active_animated_undead(caster.id, self.units)
        options = [DecisionOption(id=k, label=lbl) for k, lbl in ANIMATED_UNDEAD_KINDS]
        if existing:
            options.append(
                DecisionOption(
                    id="reassert",
                    label=f"Reassert control over existing Undead ({len(existing)} active)",
                )
            )
        choice, _ = choose(
            caster,
            "animate_dead",
            "Animate Dead",
            "Choose Skeleton or Zombie to animate (Skip cancels before spending).",
            options,
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        rank = self._spend_l3_rem_cast(caster, ability)
        if choice == "reassert" and existing:
            cap = animated_reassert_count(rank)
            renewed = existing[:cap]
            for u in renewed:
                meta = dict(u.spell_modifiers.get("animated_undead") or {})
                meta["control_rounds_left"] = 14400
                meta["commanded"] = True
                u.spell_modifiers["animated_undead"] = meta
            self._disarm()
            self._push_log(
                "spell",
                actor=caster.name,
                attack_name=ability.label,
                text=f"{caster.name} reasserts control over {len(renewed)} animated Undead for 24 hours.",
            )
            return self.to_state()

        kind = "zombie" if choice == "zombie" else "skeleton"
        count = animated_undead_count(rank)
        occ = {
            c for u in self.units.values()
            if u.hp > 0 and not u.dead
            for c in u.occupied_cells()
        } | set(getattr(self, "void_tiles", set()))
        # Pick `count` open tiles starting at `origin`, then closest walkable tiles around caster/origin.
        spawn_points: list[tuple[int, int]] = [origin]
        occ.add(origin)
        if count > 1:
            candidates = [
                (x, y)
                for x in range(self.grid.width)
                for y in range(self.grid.height)
                if self.grid.is_walkable(x, y, occ)
            ]
            candidates.sort(key=lambda p: (chebyshev_distance(origin, p), chebyshev_distance((caster.position.x, caster.position.y), p), p[1], p[0]))
            for pt in candidates:
                if len(spawn_points) >= count:
                    break
                spawn_points.append(pt)
                occ.add(pt)

        base_idx = len(existing)
        spawned: list[Unit] = []
        for i, pt in enumerate(spawn_points, start=1):
            minion = make_animated_undead(caster, pt, kind=kind, index=base_idx + i)
            self.units[minion.id] = minion
            spawned.append(minion)
            if self.initiative_order and minion.id not in self.initiative_order:
                if caster.id in self.initiative_order:
                    idx = self.initiative_order.index(caster.id) + 1
                    self.initiative_order.insert(idx, minion.id)
                    self.initiative_counts[minion.id] = self.initiative_counts.get(caster.id, 10)
                    self.initiative_rolls[minion.id] = list(self.initiative_rolls.get(caster.id, [10]))
                    if self.active_unit_id and self.active_unit_id in self.initiative_order:
                        self.initiative_index = self.initiative_order.index(self.active_unit_id)
        if "command_undead" not in caster.granted_abilities:
            caster.granted_abilities.append("command_undead")
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(m.name for m in spawned)
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Animate Dead (Level {rank} slot) and raises {len(spawned)} {kind.title()}{'s' if len(spawned) != 1 else ''}: {names}.",
        )
        self._queue_ability_playback(
            caster,
            spawned[0],
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="animate_dead",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
            ),
            target_ids=[m.id for m in spawned],
        )
        self._refresh_area_projection()
        return self.to_state()

    def _resolve_command_undead(self: GameSession, caster: Unit, ability) -> GameState:
        origin = (caster.position.x, caster.position.y)
        minions = [
            u for u in active_animated_undead(caster.id, self.units)
            if chebyshev_distance(origin, (u.position.x, u.position.y)) <= 12
        ]
        if not minions:
            raise ValueError("No animated Undead within 60 feet to command.")
        caster.bonus_available = False
        for m in minions:
            meta = dict(m.spell_modifiers.get("animated_undead") or {})
            meta["commanded"] = True
            m.spell_modifiers["animated_undead"] = meta
            if "dodge" in m.conditions:
                m.conditions = [c for c in m.conditions if c != "dodge"]
        self._disarm()
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} mentally commands {len(minions)} animated Undead within 60 feet.",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # 6. Magic Circle (SRD 5.2 pp. 145–146)
    # ------------------------------------------------------------------

    def _resolve_magic_circle(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 10 feet for Magic Circle.")
        valid = self._c5_l3_rem_valid_area_origins(caster, ability) or []
        if (aim.x, aim.y) not in valid:
            raise ValueError("Magic Circle must be centered within 10 feet.")
        ctype, _ = choose(
            caster,
            "magic_circle_type",
            "Magic Circle — Creature Type",
            "Choose the creature type warded by Magic Circle (Skip cancels before spending).",
            [DecisionOption(id=t, label=t.title()) for t in MAGIC_CIRCLE_TYPES],
        )
        if ctype == "skip":
            self._disarm()
            return self.to_state()
        if ctype not in MAGIC_CIRCLE_TYPES:
            ctype = "undead"
        mode, _ = choose(
            caster,
            "magic_circle_mode",
            "Magic Circle — Direction",
            f"Choose ward direction against {ctype.title()} (Skip cancels before spending).",
            [
                DecisionOption(id="normal", label=f"Ward Out (bars {ctype.title()} from entering)"),
                DecisionOption(id="reverse", label=f"Reverse / Trap In (bars {ctype.title()} from leaving)"),
            ],
        )
        if mode == "skip":
            self._disarm()
            return self.to_state()
        reversed_mode = mode == "reverse"
        rank = self._spend_l3_rem_cast(caster, ability)
        duration_rounds = ONE_HOUR_ROUNDS * (1 + max(0, rank - 3))
        cells = magic_circle_cells((aim.x, aim.y), self.grid)
        dc = unit_spell_save_dc(caster, "magic_circle")
        area = AreaEffect(
            id=f"magic_circle:{caster.id}",
            ability_id="magic_circle",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={
                "non_concentration": True,
                "rounds_left": duration_rounds,
                "creature_type": ctype,
                "reversed": reversed_mode,
                "dc": dc,
                "hours": 1 + max(0, rank - 3),
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "magic_circle"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        dir_label = "reversed (trapping inside)" if reversed_mode else "warding outward"
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} traces a 10-ft-radius Magic Circle ({dir_label}) vs {ctype.title()} "
                f"for {1 + max(0, rank - 3)} hr (CHA save DC {dc} vs teleport)."
            ),
        )
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="magic_circle",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _c5_l3_rem_magic_circle_blocks_move(
        self: GameSession,
        unit: Unit,
        from_xy: tuple[int, int],
        to_xy: tuple[int, int],
        *,
        is_teleport: bool = False,
    ) -> tuple[bool, str | None]:
        """Magic Circle pp. 145–146: bar nonmagical crossing (CHA save vs teleport/interplanar)."""
        utype = (unit.creature_type or "").lower()
        if not utype:
            return False, None
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id != "magic_circle":
                    continue
                if str(area.meta.get("creature_type", "")).lower() != utype:
                    continue
                cset = {(t.x, t.y) for t in area.tiles}
                reversed_mode = bool(area.meta.get("reversed"))
                crossing = (from_xy in cset and to_xy not in cset) if reversed_mode else (from_xy not in cset and to_xy in cset)
                if not crossing:
                    continue
                if not is_teleport:
                    verb = "leave" if reversed_mode else "enter"
                    return True, f"Magic Circle bars {unit.name} ({utype.title()}) from willingly {verb}ing by nonmagical means."
                dc = int(area.meta.get("dc") or unit_spell_save_dc(src, "magic_circle"))
                dice = Dice(self.rng)
                save = resolve_save(
                    dice, target=unit, score=unit.charisma, dc=dc, ability="CHA",
                    source=src, units=self.units.values(),
                )
                if not save.success:
                    return True, f"{unit.name} fails CHA save ({save.total} vs DC {dc}) against Magic Circle's barrier."
        return False, None

    def _c5_l3_rem_magic_circle_attack_disadvantage(
        self: GameSession, attacker: Unit, target: Unit
    ) -> bool:
        """Magic Circle pp. 145–146: chosen creature type has Disadvantage attacking protected targets."""
        atype = (attacker.creature_type or "").lower()
        if not atype:
            return False
        t_cells = set(target.occupied_cells())
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id != "magic_circle":
                    continue
                if str(area.meta.get("creature_type", "")).lower() != atype:
                    continue
                cset = {(t.x, t.y) for t in area.tiles}
                reversed_mode = bool(area.meta.get("reversed"))
                target_protected = not (t_cells & cset) if reversed_mode else bool(t_cells & cset)
                if target_protected:
                    return True
        return False

    def _c5_l3_rem_magic_circle_blocks_condition(
        self: GameSession, source: Unit, target: Unit, condition: str
    ) -> bool:
        """Magic Circle p. 146: protected targets cannot be Charmed, Frightened, or possessed by chosen type."""
        if condition.lower() not in {"charmed", "frightened", "possessed"}:
            return False
        return self._c5_l3_rem_magic_circle_attack_disadvantage(source, target)

    # ------------------------------------------------------------------
    # 7. Gaseous Form & End Gaseous Form (SRD 5.2 pp. 134–135)
    # ------------------------------------------------------------------

    def _resolve_gaseous_form(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        rank = self._spend_l3_rem_cast(caster, ability)
        max_targets = 1 + max(0, rank - 3)
        chosen_targets: list[Unit] = [target]
        if max_targets > 1:
            origin = (caster.position.x, caster.position.y)
            extras = [
                u for u in sorted(self.units.values(), key=lambda x: x.id)
                if u.id != target.id and u.controller == caster.controller
                and u.hp > 0 and not u.dead and "gaseous_form" not in u.conditions
                and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 1
            ]
            chosen_targets.extend(extras[: max_targets - 1])
        self._begin_concentration(caster, ability, chosen_targets)
        for u in chosen_targets:
            u.spell_modifiers["gaseous_form"] = {
                "caster_id": caster.id,
                "saved_speed_feet": u.speed_feet,
                "saved_movement_max": u.movement_max,
                "saved_movement_mode": u.movement_mode,
            }
            self._add_status(caster, u, "gaseous_form", ["gaseous_form"], rounds=ONE_HOUR_ROUNDS)
            u.speed_feet = 10
            u.movement_max = 2
            u.movement_remaining = min(u.movement_remaining, 2)
            u.movement_mode = "flight"
            if "prone" in u.conditions:
                u.conditions = [c for c in u.conditions if c != "prone"]
            if "end_gaseous_form" not in u.granted_abilities:
                u.granted_abilities.append("end_gaseous_form")
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(u.name for u in chosen_targets)
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} casts Gaseous Form (Level {rank} slot) on {names}: "
                "Fly 10 ft (hover), Resistance to B/P/S, Immunity to Prone, Advantage on STR/DEX/CON saves."
            ),
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="gaseous_form",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[u.id for u in chosen_targets],
        )
        return self.to_state()

    def _restore_gaseous_form(self: GameSession, unit: Unit) -> None:
        meta = unit.spell_modifiers.pop("gaseous_form", None)
        remove_status(unit, spell="gaseous_form")
        unit.conditions = [c for c in unit.conditions if c != "gaseous_form"]
        if isinstance(meta, dict):
            unit.speed_feet = int(meta.get("saved_speed_feet", unit.speed_feet))
            unit.movement_max = int(meta.get("saved_movement_max", unit.movement_max))
            unit.movement_mode = str(meta.get("saved_movement_mode", "ground"))
        if "end_gaseous_form" in unit.granted_abilities:
            unit.granted_abilities = [a for a in unit.granted_abilities if a != "end_gaseous_form"]

    def _resolve_end_gaseous_form(self: GameSession, unit: Unit, ability) -> GameState:
        if "gaseous_form" not in unit.conditions:
            raise ValueError("You are not in Gaseous Form.")
        self._consume_action(unit, magic=True)
        self._restore_gaseous_form(unit)
        self._disarm()
        self._push_log(
            "buff",
            actor=unit.name,
            attack_name=ability.label,
            text=f"{unit.name} ends Gaseous Form and resumes solid form.",
        )
        return self.to_state()

    def _c5_l3_rem_damage_resistance(self: GameSession, unit: Unit, damage_type: str) -> bool:
        """Gaseous Form p. 135: Resistance to Bludgeoning, Piercing, and Slashing damage."""
        if "gaseous_form" in unit.conditions and damage_type.lower() in {"bludgeoning", "piercing", "slashing"}:
            return True
        return False

    def _c5_l3_rem_condition_immunity(self: GameSession, unit: Unit, condition: str) -> bool:
        """Gaseous Form p. 135: Immunity to the Prone condition."""
        return "gaseous_form" in unit.conditions and condition.lower() == "prone"

    def _c5_l3_rem_save_advantage(self: GameSession, unit: Unit, save_ability: str) -> bool:
        """Save Advantage from Gaseous Form (STR/DEX/CON) and Conjure Animals (STR within 5 ft)."""
        ab = save_ability.upper()
        if "gaseous_form" in unit.conditions and ab in {"STR", "DEX", "CON"}:
            return True
        if ab == "STR" and "conjure_animals_str_adv" in unit.conditions:
            return True
        return False

    # ------------------------------------------------------------------
    # 8–15. Combat-Castable Exploration / Utility L3 Spells
    # ------------------------------------------------------------------

    def _resolve_remove_curse(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        if not has_active_curse(target):
            raise ValueError("That creature is not affected by any curse.")
        self._spend_l3_rem_cast(caster, ability)
        cleared: list[str] = []
        # End Bestow Curse concentration if a curser was concentrating on this target.
        for src in list(self.units.values()):
            if src.concentrating_ability == "bestow_curse" and target.id in src.concentration_target_ids:
                src.concentration_target_ids = [uid for uid in src.concentration_target_ids if uid != target.id]
                if not src.concentration_target_ids:
                    self._end_concentration(src.id)
        for cond in sorted(CURSE_CONDITIONS):
            if cond in target.conditions:
                target.conditions = [c for c in target.conditions if c != cond]
                cleared.append(cond.replace("_", " ").title())
        if any(effect.get("spell") == "geas" for effect in target.status_sources):
            cleared.append("Geas")
        remove_status(target, spell="bestow_curse")
        remove_status(target, spell="geas")
        if target.spell_modifiers.pop("bestow_curse", None) is not None and "Bestow Curse" not in cleared:
            cleared.append("Bestow Curse")
        if target.spell_modifiers.pop("cursed_attunement", None) is not None:
            cleared.append("Cursed Attunement")
        memories = target.spell_modifiers.get("modified_memories")
        if isinstance(memories, dict):
            from game_spells_l4_l6.modify_memory import restore_unit_memory

            restored_any = False
            for event_id, mem in list(memories.items()):
                if isinstance(mem, dict) and mem.get("active"):
                    if restore_unit_memory(target, str(event_id), spell_id="remove_curse"):
                        restored_any = True
            if restored_any:
                cleared.append("Modified Memory")
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Remove Curse on {target.name}, ending {', '.join(cleared) or 'all curses'}.",
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="remove_curse",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_water_breathing(self: GameSession, caster: Unit, ability) -> GameState:
        origin = (caster.position.x, caster.position.y)
        allies = [
            u for u in sorted(self.units.values(), key=lambda x: x.id)
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 6
            and "water_breathing" not in u.conditions
        ][:10]
        if not allies:
            raise ValueError("All allies within 30 feet can already breathe underwater.")
        self._spend_l3_rem_cast(caster, ability)
        for ally in allies:
            self._add_status(caster, ally, "water_breathing", ["water_breathing"], rounds=14400)
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(u.name for u in allies)
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Water Breathing (24 hr) on {names}.",
        )
        return self.to_state()

    def _resolve_water_walk(self: GameSession, caster: Unit, ability) -> GameState:
        origin = (caster.position.x, caster.position.y)
        allies = [
            u for u in sorted(self.units.values(), key=lambda x: x.id)
            if u.controller == caster.controller and u.hp > 0 and not u.dead
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 6
            and "water_walk" not in u.conditions
        ][:10]
        if not allies:
            raise ValueError("All allies within 30 feet already have Water Walk.")
        self._spend_l3_rem_cast(caster, ability)
        for ally in allies:
            self._add_status(caster, ally, "water_walk", ["water_walk"], rounds=ONE_HOUR_ROUNDS)
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(u.name for u in allies)
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Water Walk (1 hr) on {names}.",
        )
        return self.to_state()

    def _resolve_speak_with_plants(self: GameSession, caster: Unit, ability) -> GameState:
        cells = speak_with_plants_cells(caster, self.grid)
        cell_set = set(cells)
        choice, _ = choose(
            caster,
            "speak_with_plants",
            "Speak with Plants",
            "Command plants in your 30-ft Emanation (Skip cancels before spending).",
            [
                DecisionOption(id="clear_terrain", label="Clear plant Difficult Terrain (Entangle / Plant Growth)"),
                DecisionOption(id="create_difficult", label="Turn plant ground into Difficult Terrain (10 min)"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        self._spend_l3_rem_cast(caster, ability)
        self._add_status(caster, caster, "speak_with_plants", ["speak_with_plants"], rounds=TEN_MINUTES_ROUNDS)
        cleared_count = 0
        if choice == "clear_terrain":
            for src in list(self.units.values()):
                kept_areas: list[AreaEffect] = []
                for area in src.area_effects:
                    if area.ability_id in PLANT_TERRAIN_AREAS:
                        remaining = [t for t in area.tiles if (t.x, t.y) not in cell_set]
                        if len(remaining) < len(area.tiles):
                            cleared_count += len(area.tiles) - len(remaining)
                        if remaining:
                            area.tiles = remaining
                            kept_areas.append(area)
                        elif src.concentrating_ability == area.ability_id:
                            self._end_concentration(src.id)
                    else:
                        kept_areas.append(area)
                src.area_effects = kept_areas
            if hasattr(self, "difficult_terrain") and isinstance(self.difficult_terrain, set):
                before = len(self.difficult_terrain)
                self.difficult_terrain.difference_update(cell_set)
                cleared_count += before - len(self.difficult_terrain)
            note = f"clearing {cleared_count} overgrown tile{'s' if cleared_count != 1 else ''}" if cleared_count else "parting undergrowth within 30 ft"
        else:
            area = AreaEffect(
                id=f"speak_with_plants_terrain:{caster.id}",
                ability_id="speak_with_plants_terrain",
                source_id=caster.id,
                slot_level=3,
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                tiles=[Vec2(x=x, y=y) for x, y in cells],
                meta={"non_concentration": True, "rounds_left": TEN_MINUTES_ROUNDS, "difficult_terrain": True},
            )
            caster.area_effects = [
                a for a in caster.area_effects if a.ability_id != "speak_with_plants_terrain"
            ] + [area]
            note = "turning plants within 30 ft into Difficult Terrain for 10 minutes"
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Speak with Plants, {note}.",
        )
        return self.to_state()

    def _resolve_tongues(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        if "tongues" in target.conditions:
            raise ValueError(f"{target.name} is already under the effect of Tongues.")
        self._spend_l3_rem_cast(caster, ability)
        self._add_status(caster, target, "tongues", ["tongues"], rounds=ONE_HOUR_ROUNDS)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Tongues on {target.name} (1 hr: understands and speaks/signs any language).",
        )
        return self.to_state()

    def _resolve_major_image(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a point within 120 feet for Major Image.")
        choice, _ = choose(
            caster,
            "major_image",
            "Major Image",
            "Choose the 20-ft Cube multisensory illusion to conjure (Skip cancels before spending).",
            [DecisionOption(id=k, label=lbl) for k, lbl in MAJOR_IMAGE_FORMS],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        form = choice if choice in dict(MAJOR_IMAGE_FORMS) else "spectral_guardian"
        rank = self._spend_l3_rem_cast(caster, ability)
        # SRD 5.2 p. 147: cast at Level 4+, lasts until dispelled WITHOUT Concentration!
        permanent_no_conc = rank >= 4
        if not permanent_no_conc:
            self._begin_concentration(caster, ability, [caster])
        cells = major_image_cells((aim.x, aim.y), self.grid)
        dc = unit_spell_save_dc(caster, "major_image")
        area = AreaEffect(
            id=f"major_image:{caster.id}",
            ability_id="major_image",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={
                "non_concentration": permanent_no_conc,
                "rounds_left": 0 if permanent_no_conc else TEN_MINUTES_ROUNDS,
                "form": form,
                "dc": dc,
                "disbelieved_by": [],
                "multisensory": True,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "major_image"] + [area]
        if "move_major_image" not in caster.granted_abilities:
            caster.granted_abilities.append("move_major_image")
        overlapped = self._c5_l3_rem_major_image_overlap_disbelief(area)
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        dur_note = "until dispelled, no Concentration" if permanent_no_conc else "Concentration, 10 min"
        ov_note = f" ({', '.join(overlapped)} touches it and discerns the illusion.)" if overlapped else ""
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} conjures a Major Image (20-ft Cube, {form.replace('_', ' ')}, {dur_note}, Study Investigation DC {dc}).{ov_note}",
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="major_image",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _resolve_move_major_image(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        area = next((a for a in caster.area_effects if a.ability_id == "major_image"), None)
        if area is None:
            raise ValueError("Major Image is not active.")
        if aim is None:
            raise ValueError("Choose a new point within 120 feet for Major Image.")
        if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 24:
            raise ValueError("That destination is beyond 120 feet.")
        self._consume_action(caster, magic=True)
        cells = major_image_cells((aim.x, aim.y), self.grid)
        area.origin = aim
        area.tiles = [Vec2(x=x, y=y) for x, y in cells]
        overlapped = self._c5_l3_rem_major_image_overlap_disbelief(area)
        self._disarm()
        self._refresh_area_projection()
        ov_note = f" ({', '.join(overlapped)} touches it and discerns the illusion.)" if overlapped else ""
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} moves Major Image (20-ft Cube) to ({aim.x}, {aim.y}).{ov_note}",
        )
        return self.to_state()

    def _c5_l3_rem_major_image_overlap_disbelief(self: GameSession, area: AreaEffect) -> list[str]:
        """Major Image p. 147: physical interaction immediately reveals the illusion."""
        cells = {(t.x, t.y) for t in area.tiles}
        disbelieved = list(area.meta.get("disbelieved_by", []))
        newly: list[str] = []
        for u in sorted(self.units.values(), key=lambda x: x.id):
            if u.id == area.source_id or u.controller == "scenery" or u.hp <= 0 or u.dead or u.id in disbelieved:
                continue
            if cells & set(u.occupied_cells()):
                disbelieved.append(u.id)
                newly.append(u.name)
        area.meta["disbelieved_by"] = disbelieved
        return newly

    def _c5_l3_rem_study_major_image(self: GameSession, investigator: Unit, area: AreaEffect) -> bool:
        """Major Image p. 147: Study action INT (Investigation) check vs Save DC reveals illusion."""
        dc = int(area.meta.get("dc", 13))
        dice = Dice(self.rng)
        roll = dice.roll(1, 20) + ability_modifier(investigator.intelligence)
        if roll >= dc:
            disbelieved = list(area.meta.get("disbelieved_by", []))
            if investigator.id not in disbelieved:
                disbelieved.append(investigator.id)
                area.meta["disbelieved_by"] = disbelieved
            return True
        return False

    def _resolve_meld_into_stone(self: GameSession, caster: Unit, ability) -> GameState:
        if "melded_in_stone" in caster.conditions:
            raise ValueError("You are already melded into stone.")
        self._spend_l3_rem_cast(caster, ability)
        self._add_status(caster, caster, "meld_into_stone", ["melded_in_stone"], rounds=4800)
        caster.spell_modifiers["meld_into_stone"] = {
            "entry_pos": [caster.position.x, caster.position.y],
        }
        if "exit_meld_into_stone" not in caster.granted_abilities:
            caster.granted_abilities.append("exit_meld_into_stone")
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} steps into solid stone (Meld into Stone, 8 hr — undetectable, self-spells only, 5 ft movement to exit).",
        )
        return self.to_state()

    def _resolve_exit_meld_into_stone(self: GameSession, caster: Unit, ability) -> GameState:
        if "melded_in_stone" not in caster.conditions:
            raise ValueError("You are not melded into stone.")
        if caster.movement_remaining < 1:
            raise ValueError("Requires 5 feet of movement to exit the stone.")
        caster.movement_remaining = max(0.0, caster.movement_remaining - 1.0)
        remove_status(caster, spell="meld_into_stone")
        caster.conditions = [c for c in caster.conditions if c != "melded_in_stone"]
        caster.spell_modifiers.pop("meld_into_stone", None)
        caster.granted_abilities = [a for a in caster.granted_abilities if a != "exit_meld_into_stone"]
        self._disarm()
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} spends 5 feet of movement and emerges from the stone.",
        )
        return self.to_state()

    def _c5_l3_rem_expel_from_stone(
        self: GameSession, unit: Unit, *, complete_destruction: bool = False
    ) -> int:
        """Meld into Stone p. 148: partial destruction expels (6d6 Force + Prone); complete deals 50 Force + Prone."""
        if "melded_in_stone" not in unit.conditions:
            return 0
        dice = Dice(self.rng)
        raw = 50 if complete_destruction else dice.roll(6, 6)
        remove_status(unit, spell="meld_into_stone")
        unit.conditions = [c for c in unit.conditions if c != "melded_in_stone"]
        unit.spell_modifiers.pop("meld_into_stone", None)
        unit.granted_abilities = [a for a in unit.granted_abilities if a != "exit_meld_into_stone"]
        dealt = self._hurt(unit, raw, dice, damage_type="force", spell="meld_into_stone")
        if "prone" not in unit.conditions and "prone" not in unit.condition_immunities:
            unit.conditions.append("prone")
        self._push_log(
            "damage",
            actor=unit.name,
            target=unit.name,
            damage=dealt,
            attack_name="Meld into Stone",
            text=f"Shattered stone expels {unit.name} Prone for {dealt} Force damage!",
        )
        return dealt

    def _resolve_nondetection(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        if "nondetection" in target.conditions:
            raise ValueError(f"{target.name} is already protected by Nondetection.")
        self._spend_l3_rem_cast(caster, ability)
        self._add_status(caster, target, "nondetection", ["nondetection"], rounds=4800)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=f"{caster.name} casts Nondetection on {target.name} (8 hr: hidden from Divination & scrying).",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Combat Glyph of Warding Detonation Trigger (SRD 5.2 pp. 136–137)
    # ------------------------------------------------------------------

    def _c5_l3_rem_trigger_glyphs(self: GameSession, unit: Unit) -> int:
        """Detonate any armed Glyph of Warding whose trigger cells `unit` entered. Returns count fired."""
        if unit.controller == "scenery" or unit.hp <= 0 or unit.dead:
            return 0
        u_cells = set(unit.occupied_cells())
        fired = 0
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id != "glyph_of_warding":
                    continue
                if unit.controller == src.controller and not area.meta.get("affects_allies"):
                    continue
                if not (u_cells & {(t.x, t.y) for t in area.tiles}):
                    continue
                fired += 1
                src.area_effects = [a for a in src.area_effects if a.id != area.id]
                glyph_mode = str(area.meta.get("mode", "explosive_rune"))
                dc = int(area.meta.get("dc") or unit_spell_save_dc(src, "glyph_of_warding"))
                rank = max(3, int(area.slot_level or 3))
                if glyph_mode == "explosive_rune":
                    dmg_type = str(area.meta.get("damage_type", "fire"))
                    dice_count = 5 + max(0, rank - 3)
                    dice = Dice(self.rng)
                    raw = dice.roll(dice_count, 8)
                    blast = set(sphere_cells((area.origin.x, area.origin.y), 4, self.grid))
                    victims = [
                        v for v in self.units.values()
                        if v.controller != "scenery" and v.hp > 0 and not v.dead
                        and blast & set(v.occupied_cells())
                    ]
                    self._push_log(
                        "spell",
                        actor=src.name,
                        attack_name="Glyph of Warding",
                        text=f"Glyph of Warding erupts ({dice_count}d8 = {raw} {dmg_type.title()})!",
                    )
                    for v in victims:
                        save = resolve_save(
                            dice, target=v, score=v.dexterity, dc=dc, ability="DEX",
                            source=src, units=self.units.values(),
                        )
                        dmg = raw // 2 if save.success else raw
                        dealt = self._hurt(v, dmg, dice, damage_type=dmg_type, source=src, spell="glyph_of_warding")
                        self._push_log(
                            "damage",
                            actor=src.name,
                            target=v.name,
                            damage=dealt,
                            attack_name="Glyph of Warding",
                            text=f"Glyph of Warding: {v.name} takes {dealt} {dmg_type.title()} damage ({save.total} vs DC {dc}).",
                        )
                else:
                    stored = str(area.meta.get("stored_spell", "bestow_curse"))
                    self._add_status(src, unit, f"glyph_{stored}", [stored], rounds=ONE_MINUTE_ROUNDS)
                    self._push_log(
                        "spell",
                        actor=src.name,
                        target=unit.name,
                        attack_name="Glyph of Warding",
                        text=f"Spell Glyph triggers on {unit.name}, unleashing {stored.replace('_', ' ').title()}!",
                    )
                self._refresh_area_projection()
        return fired

    # ------------------------------------------------------------------
    # Lifecycle hooks: Turn Start, Turn End, Movement, Concentration End
    # ------------------------------------------------------------------

    def _c5_l3_rem_turn_start(self: GameSession, unit: Unit) -> None:
        """Start-of-turn hooks: reset Conjure Animals ledger, return from Blink, uncommanded Undead Dodge."""
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "conjure_animals":
                    area.meta["hit_this_turn"] = []
                    if src.id == unit.id:
                        area.meta["pack_moved_this_turn"] = False
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            if "gaseous_form" in unit.conditions:
                self._restore_gaseous_form(unit)
            return
        # Blink p. 114: return from Ethereal Plane at start of caster's turn.
        if "ethereal_blink" in unit.conditions:
            self._return_from_blink(unit)
        # If Blink spell duration ended while vanished, still return safely.
        if "blink" not in unit.conditions and "ethereal_blink" in unit.conditions:
            self._return_from_blink(unit)
        # Animate Dead p. 108: if uncommanded, undead takes the Dodge action.
        if (unit.summon_kind or "").startswith("animate_dead_"):
            meta = dict(unit.spell_modifiers.get("animated_undead") or {})
            if not meta.get("commanded", False):
                unit.action_available = False
                if "dodge" not in unit.conditions:
                    unit.conditions.append("dodge")
                self._push_log(
                    "buff",
                    actor=unit.name,
                    attack_name="Animate Dead",
                    text=f"{unit.name} received no command and takes the Dodge action.",
                )
            else:
                # Reset command flag for the next round until owner spends Bonus Action again.
                meta["commanded"] = False
                unit.spell_modifiers["animated_undead"] = meta
        self._sync_conjure_animals_str_aura(unit)

    def _c5_l3_rem_turn_end(self: GameSession, unit: Unit) -> None:
        """End-of-turn hooks: Blink 1d6 ethereal roll, Conjure Animals turn-end DEX save."""
        if unit.dead or unit.controller == "scenery":
            return
        # Conjure Animals p. 118: creature ending its turn within 10 ft of pack makes DEX save.
        if unit.hp > 0:
            for src in list(self.units.values()):
                if src.controller == unit.controller or src.hp <= 0 or src.dead:
                    continue
                for area in list(src.area_effects):
                    if area.ability_id == "conjure_animals":
                        self._trigger_conjure_animals_area(src, area, only_unit=unit)
        # Blink p. 113: roll 1d6 at end of turn; 4–6 vanishes to Ethereal Plane.
        if unit.hp > 0 and "blink" in unit.conditions and "ethereal_blink" not in unit.conditions:
            roll = Dice(self.rng).roll(1, 6)
            if roll >= 4:
                unit.conditions.append("ethereal_blink")
                meta = dict(unit.spell_modifiers.get("blink") or {})
                meta["vanished"] = True
                meta["vanished_from"] = [unit.position.x, unit.position.y]
                meta["last_roll"] = roll
                unit.spell_modifiers["blink"] = meta
                self._push_log(
                    "buff",
                    actor=unit.name,
                    attack_name="Blink",
                    text=f"Blink (1d6 = {roll}): {unit.name} vanishes into the Ethereal Plane until next turn!",
                )
            else:
                meta = dict(unit.spell_modifiers.get("blink") or {})
                meta["vanished"] = False
                meta["last_roll"] = roll
                unit.spell_modifiers["blink"] = meta
                self._push_log(
                    "check",
                    actor=unit.name,
                    attack_name="Blink",
                    text=f"Blink (1d6 = {roll}): {unit.name} remains on the Material Plane.",
                )
        # Reset Conjure Animals per-turn ledger at turn end as well.
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "conjure_animals":
                    area.meta["hit_this_turn"] = []

    def _c5_l3_rem_on_unit_moved(self: GameSession, unit: Unit) -> None:
        """On-move hooks: Conjure Animals entry & aura sync, Major Image physical disbelief, Glyph trigger."""
        if unit.controller == "scenery" or unit.dead or unit.hp <= 0:
            return
        self._sync_conjure_animals_str_aura(unit)
        # If hostile moved within 10 ft of an enemy's Conjure Animals pack, trigger DEX save (1/turn).
        for src in list(self.units.values()):
            if src.controller == unit.controller or src.hp <= 0 or src.dead:
                continue
            for area in list(src.area_effects):
                if area.ability_id == "conjure_animals":
                    self._trigger_conjure_animals_area(src, area, only_unit=unit)
        # Physical contact reveals Major Image (SRD p. 147).
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "major_image":
                    newly = self._c5_l3_rem_major_image_overlap_disbelief(area)
                    for name in newly:
                        self._push_log(
                            "spell",
                            actor=name,
                            attack_name="Major Image",
                            text=f"{name} passes through Major Image, revealing it to be an illusion.",
                        )
        # Detonate armed Glyph of Warding if entered.
        self._c5_l3_rem_trigger_glyphs(unit)

    def _c5_l3_rem_end_concentration(self: GameSession, caster_id: str, ability_id: str) -> None:
        """Clean up Concentration-bound L3 remaining spells when Concentration drops."""
        caster = self.units.get(caster_id)
        if ability_id == "conjure_animals" and caster is not None:
            caster.area_effects = [a for a in caster.area_effects if a.ability_id != "conjure_animals"]
            caster.conditions = [c for c in caster.conditions if c != "conjure_animals_str_adv"]
            caster.granted_abilities = [a for a in caster.granted_abilities if a != "move_conjure_animals"]
        elif ability_id == "wind_wall" and caster is not None:
            caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wind_wall"]
        elif ability_id == "gaseous_form":
            for u in self.units.values():
                meta = u.spell_modifiers.get("gaseous_form")
                if isinstance(meta, dict) and meta.get("caster_id") == caster_id:
                    self._restore_gaseous_form(u)
        elif ability_id == "major_image" and caster is not None:
            # Keep L4+ permanent non-Concentration Major Image intact!
            caster.area_effects = [
                a for a in caster.area_effects
                if not (a.ability_id == "major_image" and not a.meta.get("non_concentration"))
            ]
            if not any(a.ability_id == "major_image" for a in caster.area_effects):
                caster.granted_abilities = [a for a in caster.granted_abilities if a != "move_major_image"]
