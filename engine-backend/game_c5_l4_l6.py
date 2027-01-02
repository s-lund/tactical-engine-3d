"""C5 Level 4, Level 5, and Level 6 SRD 5.2 spell combat resolvers & lifecycle hooks.

Canonical rules (Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Level 4 (20): Aura of Life (p. 111), Death Ward (p. 122), Blight (p. 113),
  Ice Storm (pp. 141–142), Freedom of Movement (p. 134), Polymorph (pp. 153–154),
  Arcane Eye (p. 110), Charm Monster (pp. 114–115), Banishment (p. 112),
  Black Tentacles (p. 113), Confusion (p. 117), Dimension Door (pp. 123–124),
  Fire Shield (p. 132), Greater Invisibility (p. 137), Guardian of Faith (p. 137),
  Phantasmal Killer (p. 152), Resilient Sphere (p. 158), Stoneskin (p. 165),
  Vitriolic Sphere (p. 172), Wall of Fire (p. 172).
- Level 5 (18): Greater Restoration (p. 137), Mass Cure Wounds (p. 147),
  Wall of Stone (p. 173), Cone of Cold (p. 117), Tree Stride (p. 170),
  Insect Plague (p. 143), Legend Lore (p. 144, exploration), Summon Dragon (p. 166),
  Cloudkill (p. 116), Contagion (p. 119), Dominate Person (p. 126),
  Flame Strike (p. 132), Hold Monster (pp. 140–141), Raise Dead (p. 157, exploration),
  Wall of Force (p. 172), Dispel Evil and Good (p. 124), Animate Objects (pp. 108–109),
  Telekinesis (pp. 167–168).
- Level 6 (14): Blade Barrier (p. 113), Chain Lightning (p. 114),
  Circle of Death (p. 115), Disintegrate (p. 124), Eyebite (p. 129),
  Globe of Invulnerability (p. 136), Harm (p. 139), Heal (p. 139),
  Heroes' Feast (p. 140, exploration), Irresistible Dance (p. 143),
  Sunbeam (pp. 166–167), True Seeing (p. 171), Freezing Sphere (p. 134),
  Wall of Thorns (p. 173).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import chebyshev_distance, facing_toward
from feature_choices import choose
from grid import step_cost
from los import has_los, occluder_cells
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, ProjectileSpec, Unit, Vec2, Vec3
from srd.abilities import spellcasting_modifier, unit_spell_save_dc
from srd.c5_l3_spells import cube_cells, emanation_cells, line_cells, sphere_cells
from srd.c5_l4_l6_spells import (
    ANIMATED_OBJECT_SIZES,
    BANISHMENT_EXTRAPROPER_TYPES,
    CONTAGION_ABILITIES,
    DISPEL_EVIL_GOOD_TYPES,
    DRACONIC_ELEMENTS,
    EYEBITE_MODES,
    FIRE_SHIELD_MODES,
    L4_L6_AREAS,
    L4_L6_FOLLOWUPS,
    L4_L6_SPELLS,
    POLYMORPH_BEASTS,
    cone_cells,
    hot_side_cells,
    make_animated_object_unit,
    make_draconic_spirit_unit,
    spawn_tiles_for_footprint,
    spend_l4_l6_slot,
    wall_line_cells,
    wall_ring_cells,
)
from srd.dice import Dice, ability_modifier
from srd.feature_rules import is_subclass
from srd.saves import resolve_save
from srd.spell_benefits import GLOBE, GLOBE_ROUNDS, age_held_globe
from srd.status import damage_after_traits, remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


def _vec3(x: int, y: int) -> Vec3:
    return Vec3(x=x, y=y, z=0)


def _min_cell_dist(u1: Unit, u2: Unit) -> int:
    return min(
        chebyshev_distance(c1, c2)
        for c1 in u1.occupied_cells()
        for c2 in u2.occupied_cells()
    )


def _unit_cr_or_level(unit: Unit) -> int:
    """Best available CR or class level for Polymorph (p. 153)."""
    meta_cr = (unit.spell_modifiers.get("cr") or {}).get("value") if isinstance(unit.spell_modifiers.get("cr"), dict) else None
    if isinstance(meta_cr, (int, float)):
        return int(meta_cr)
    return max(1, int(unit.class_level or 1))


def _is_tree_scenery(unit: Unit) -> bool:
    """Living tree scenery check for Tree Stride (p. 170)."""
    if unit.controller != "scenery":
        return False
    kind = (unit.kind or "").lower()
    name = (unit.name or "").lower()
    return any(tok in kind or tok in name for tok in ("tree", "oak", "birch", "pine", "willow", "treant"))


class C5L4L6Mixin:
    # ------------------------------------------------------------------
    # Slot & casting helper (works pre- and post-models.py L4-L6 fields)
    # ------------------------------------------------------------------

    def _spend_l4_l6_cast(self: GameSession, caster: Unit, ability) -> int:
        """Validate and spend Action/Bonus + L4–L6 spell slot; returns spent slot rank."""
        if ability.disabled_reason:
            raise ValueError(ability.disabled_reason)
        from srd.c5_tier4 import update_tier4_meta
        update_tier4_meta(caster, overchannel_cast_spell=None)
        min_rank = int(ability.slot_level or 0)
        requested = getattr(ability, "paid_slot_level", None)
        if min_rank >= 1 and caster.leveled_spell_this_turn:
            raise ValueError("You already cast a leveled spell this turn.")
        if ability.cost == "action":
            self._consume_action(caster, magic=True)
        elif ability.cost == "bonus":
            if not caster.bonus_available:
                raise ValueError("You already used your Bonus Action this turn.")
            caster.bonus_available = False
        # Standard Invisibility breaks on casting; Greater Invisibility persists (SRD p. 137).
        if "greater_invisibility" not in caster.conditions and hasattr(self, "_status_break_invisibility"):
            self._status_break_invisibility(caster)
        if hasattr(self, "_break_sanctuary_if_active"):
            self._break_sanctuary_if_active(caster, reason=f"casting {ability.label}", exclude_spell=ability.id)
        if ability.resource and ability.resource.startswith("block:"):
            left = caster.feature_uses.get(ability.resource, 0)
            if left < ability.resource_cost:
                raise ValueError("No uses remaining.")
            caster.feature_uses[ability.resource] = left - ability.resource_cost
            if min_rank >= 1:
                caster.leveled_spell_this_turn = True
            return max(1, min_rank)
        if min_rank >= 1:
            if hasattr(self, "_commit_scroll_if_active") and self._commit_scroll_if_active(caster, ability):
                return min_rank
            if requested is None or requested == min_rank:
                from srd.c5_species import consume_species_free_cast
                from srd.c5_warlock import consume_warlock_free_cast
                if consume_warlock_free_cast(caster, ability.id) or consume_species_free_cast(caster, ability.id):
                    caster.leveled_spell_this_turn = True
                    return min_rank
            rank = spend_l4_l6_slot(caster, min_rank, requested_rank=requested)
            caster.leveled_spell_this_turn = True
            return rank
        return 0

    # ------------------------------------------------------------------
    # Defensive/protective queries shared across combat & hooks
    # ------------------------------------------------------------------

    def _aura_of_life_protects(self: GameSession, unit: Unit) -> bool:
        """Aura of Life p. 111 (and 1214 Coven Marsh-Ward charm): True if unit carries an active
        Coven Marsh-Ward charm or stands inside a living ally's 30-ft Aura of Life Emanation."""
        if unit.controller == "scenery" or unit.dead:
            return False
        if any(
            entry.get("spell") == "aura_of_life" and entry.get("source") == "coven_marsh_ward"
            for entry in unit.status_sources
        ):
            return True
        u_cells = set(unit.occupied_cells())
        for src in self.units.values():
            if src.controller != unit.controller or src.hp <= 0 or src.dead:
                continue
            for area in src.area_effects:
                if area.ability_id == "aura_of_life" and (u_cells & {(t.x, t.y) for t in area.tiles}):
                    return True
        return False

    def _is_enclosed_in_resilient_sphere(self: GameSession, unit: Unit) -> bool:
        return "resilient_sphere" in unit.conditions

    def _is_blocked_by_globe_of_invulnerability(
        self: GameSession,
        caster: Unit,
        spell_level: int,
        target_cells: set[tuple[int, int]],
    ) -> bool:
        """Globe of Invulnerability p. 136: blocks spells of level <= max_blocked cast from outside."""
        if spell_level <= 0:
            return False
        c_cells = set(caster.occupied_cells())
        for src in self.units.values():
            if src.dead or src.hp <= 0:
                continue
            for area in src.area_effects:
                if area.ability_id != "globe_of_invulnerability":
                    continue
                max_blocked = int(area.meta.get("max_blocked_level", 5))
                if spell_level > max_blocked:
                    continue
                g_tiles = {(t.x, t.y) for t in area.tiles}
                caster_inside = bool(c_cells & g_tiles)
                target_inside = bool(target_cells & g_tiles)
                if not caster_inside and target_inside:
                    return True
        return False

    def _apply_death_ward_check(self: GameSession, unit: Unit, *, instant_death: bool = False) -> bool:
        """Death Ward p. 122: drop to 1 HP instead of 0 once, or negate an instant-death effect."""
        if "death_ward" not in unit.conditions:
            return False
        if not instant_death and unit.hp > 0:
            return False
        remove_status(unit, spell="death_ward")
        unit.conditions = [c for c in unit.conditions if c != "death_ward"]
        unit.timed_conditions.pop("death_ward", None)
        if not instant_death:
            unit.hp = 1
            unit.dead = False
            unit.death_failures = 0
            unit.death_successes = 0
            unit.stable = False
            unit.conditions = [c for c in unit.conditions if c not in {"downed", "unconscious"}]
            self._push_log(
                "buff", actor=unit.name, attack_name="Death Ward",
                text=f"Death Ward flashes and saves {unit.name}, leaving them at 1 Hit Point!",
            )
        else:
            self._push_log(
                "buff", actor=unit.name, attack_name="Death Ward",
                text=f"Death Ward negates the instant-death effect on {unit.name} and ends.",
            )
        return True

    def _apply_fire_shield_backlash(self: GameSession, defender: Unit, attacker: Unit, dice: Dice) -> int:
        """Fire Shield p. 132: melee hit within 5 ft erupts for 2d8 Fire (warm) or 2d8 Cold (chill)."""
        if "fire_shield" not in defender.conditions or attacker.hp <= 0 or attacker.dead:
            return 0
        if _min_cell_dist(defender, attacker) > 1:
            return 0
        meta = defender.spell_modifiers.get("fire_shield") or {}
        mode = str(meta.get("mode", "warm"))
        dmg_type = "fire" if mode == "warm" else "cold"
        raw = dice.roll(2, 8)
        dealt = self._l4_l6_hurt(attacker, raw, dice, damage_type=dmg_type, source=defender, spell="fire_shield")
        self._push_log(
            "damage", actor=defender.name, target=attacker.name, damage=dealt, attack_name="Fire Shield",
            text=f"{defender.name}'s Fire Shield erupts, dealing {dealt} {dmg_type.title()} damage to {attacker.name}!",
        )
        return dealt

    def _l4_l6_hurt(
        self: GameSession,
        target: Unit,
        amount: int,
        dice: Dice,
        *,
        damage_type: str = "",
        source: Unit | None = None,
        spell: str | None = None,
        components: list[tuple[int, str]] | None = None,
    ) -> int:
        """Damage helper honoring Resilient Sphere, Aura of Life, Stoneskin, Fire Shield, Death Ward, Polymorph."""
        if self._is_enclosed_in_resilient_sphere(target):
            return 0
        # Apply L4-L6 temporary resistances (Aura of Life Necrotic, Stoneskin B/P/S, Fire Shield Cold/Fire).
        extra_res: set[str] = set()
        if self._aura_of_life_protects(target):
            extra_res.add("necrotic")
        if "stoneskin" in target.conditions:
            extra_res.update({"bludgeoning", "piercing", "slashing"})
        if "fire_shield" in target.conditions:
            mode = str((target.spell_modifiers.get("fire_shield") or {}).get("mode", "warm"))
            extra_res.add("cold" if mode == "warm" else "fire")
        if "draconic_shared_resistance" in target.conditions:
            elem = str((target.spell_modifiers.get("draconic_shared_resistance") or {}).get("element", ""))
            if elem:
                extra_res.add(elem)
        added_res = [r for r in extra_res if r not in target.damage_resistances]
        if added_res:
            target.damage_resistances.extend(added_res)
        try:
            dealt = self._hurt(
                target, amount, dice,
                damage_type=damage_type,
                source=source,
                spell=spell,
                components=components,
            )
        finally:
            if added_res:
                target.damage_resistances = [r for r in target.damage_resistances if r not in added_res]
        if dealt > 0:
            self._c5_l4_l6_on_damage(target, dealt, source=source)
        return dealt

    def _end_eyebite_sleep(self: GameSession, unit: Unit) -> None:
        remove_status(unit, spell="eyebite")
        unit.conditions = [c for c in unit.conditions if c not in {"eyebite_asleep", "unconscious", "incapacitated"}]
        unit.spell_modifiers.pop("eyebite_affliction", None)

    def _c5_l4_l6_on_damage(
        self: GameSession,
        unit: Unit,
        amount: int,
        *,
        source: Unit | None = None,
        melee: bool = False,
    ) -> None:
        """Handle post-damage L4–L6 triggers: Death Ward, Polymorph revert, Charm Monster break, Dominate retry, Fire Shield."""
        if amount <= 0:
            return
        # Death Ward (p. 122)
        if unit.hp <= 0:
            self._apply_death_ward_check(unit, instant_death=False)
        # Polymorph (p. 153): ends early when Temp HP reaches 0.
        if "polymorphed" in unit.conditions and unit.temp_hp <= 0:
            self._revert_polymorph(unit)
        # Charm Monster (p. 115): ends if caster or caster's allies damage the target.
        if "charm_monster" in unit.conditions and source is not None:
            meta = unit.spell_modifiers.get("charm_monster") or {}
            if source.controller == meta.get("caster_side"):
                remove_status(unit, spell="charm_monster")
                unit.conditions = [c for c in unit.conditions if c not in {"charm_monster", "charmed"}]
                unit.spell_modifiers.pop("charm_monster", None)
                self._push_log("buff", actor=unit.name, text=f"Damage breaks Charm Monster on {unit.name}!")
        # Dominate Person (p. 126): repeats WIS save whenever damaged.
        if "dominated" in unit.conditions and unit.hp > 0 and not unit.dead:
            meta = unit.spell_modifiers.get("dominate_person") or {}
            caster = self.units.get(str(meta.get("caster_id", "")))
            if caster is not None and not caster.dead:
                dc = unit_spell_save_dc(caster, "dominate_person")
                save = resolve_save(
                    Dice(self.rng), target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                    condition="charmed", source=caster, units=self.units.values(),
                )
                if save.success:
                    self._end_dominate_person(unit)
                    self._push_log(
                        "buff", actor=unit.name, attack_name="Dominate Person",
                        text=f"Taking damage snaps {unit.name} out of Dominate Person ({save.total} vs DC {dc})!",
                    )
        # Eyebite Asleep (p. 129): target wakes up if it takes any damage.
        if "eyebite_asleep" in unit.conditions:
            self._end_eyebite_sleep(unit)
            self._push_log(
                "buff", actor=unit.name, attack_name="Eyebite",
                text=f"Damage wakes {unit.name} from Eyebite's magical sleep!",
            )
        # Fire Shield melee backlash (p. 132)
        if melee and source is not None and "fire_shield" in unit.conditions:
            self._apply_fire_shield_backlash(unit, source, Dice(self.rng))
        from game_spells_l4_l6 import run_on_damage
        run_on_damage(self, unit, amount, source=source, melee=melee)
        from game_spells_l7_l9 import run_on_damage as _run_l7_l9_on_damage
        _run_l7_l9_on_damage(self, unit, amount, source=source, melee=melee)

    # ------------------------------------------------------------------
    # Area preview & valid origins
    # ------------------------------------------------------------------

    def _c5_l4_l6_area_preview(
        self: GameSession, caster: Unit, ability, aim: Vec2
    ) -> tuple[list[tuple[int, int]], list[Unit]] | None:
        aid = ability.id
        if aid not in L4_L6_AREAS:
            return None
        origin = (caster.position.x, caster.position.y)
        pt = (aim.x, aim.y)
        rank = int(getattr(ability, "paid_slot_level", None) or ability.slot_level or 4)
        if aid in {"ice_storm", "vitriolic_sphere", "insect_plague", "cloudkill"}:
            cells = sphere_cells(pt, 4, self.grid)
        elif aid == "black_tentacles":
            cells = cube_cells(pt, 4, self.grid)
        elif aid == "confusion":
            radius = 2 + max(0, rank - 4)
            cells = sphere_cells(pt, radius, self.grid)
        elif aid == "mass_cure_wounds":
            cells = sphere_cells(pt, 6, self.grid)
        elif aid == "cone_of_cold":
            cells = cone_cells(origin, pt, 12, self.grid)
        elif aid == "flame_strike":
            cells = sphere_cells(pt, 2, self.grid)
        elif aid in {"circle_of_death", "freezing_sphere", "freezing_sphere_hurl"}:
            cells = sphere_cells(pt, 12, self.grid)
        elif aid in {"sunbeam", "sunbeam_bolt"}:
            cells = line_cells(origin, pt, 12, self.grid)
        elif aid in {"wall_of_fire", "wall_of_stone", "wall_of_force", "blade_barrier", "wall_of_thorns"}:
            cells = wall_line_cells(pt, 12 if aid in {"wall_of_fire", "wall_of_thorns", "blade_barrier"} else 10, "ew", self.grid)
        elif aid in {"dimension_door", "tree_stride_step"}:
            cells = [pt]
        elif aid == "summon_dragon":
            cells = [
                (pt[0] + ox, pt[1] + oy)
                for ox in range(2) for oy in range(2)
                if 0 <= pt[0] + ox < self.grid.width and 0 <= pt[1] + oy < self.grid.height
            ]
        elif aid == "animate_objects":
            cells = [pt]
        elif aid == "guardian_of_faith":
            cells = [
                (pt[0] + ox, pt[1] + oy)
                for ox in range(2) for oy in range(2)
                if 0 <= pt[0] + ox < self.grid.width and 0 <= pt[1] + oy < self.grid.height
            ]
        else:
            from game_spells_l4_l6 import run_area_preview
            return run_area_preview(self, caster, ability, aim)
        cell_set = set(cells)
        if aid == "mass_cure_wounds":
            hits = [
                u for u in self.units.values()
                if u.controller == caster.controller and u.hp > 0 and not u.dead
                and cell_set & set(u.occupied_cells())
            ][:6]
        else:
            hits = [
                u for u in self.units.values()
                if u.id != caster.id and u.hp > 0 and not u.dead
                and u.controller != "scenery" and cell_set & set(u.occupied_cells())
            ]
        return cells, hits

    def _c5_l4_l6_valid_area_origins(self: GameSession, caster: Unit, ability) -> list[tuple[int, int]] | None:
        aid = ability.id
        occ = {c for u in self.units.values() if u.hp > 0 and not u.dead for c in u.occupied_cells()}
        void = getattr(self, "void_tiles", set())
        if aid == "guardian_of_faith":
            return spawn_tiles_for_footprint(caster, self.grid, occ, void, footprint=2, range_squares=6)
        if aid == "summon_dragon":
            return spawn_tiles_for_footprint(caster, self.grid, occ, void, footprint=2, range_squares=12)
        if aid == "dimension_door":
            occ_other = {
                c for u in self.units.values()
                if u.id != caster.id and u.hp > 0 and not u.dead
                for c in u.occupied_cells()
            }
            return spawn_tiles_for_footprint(caster, self.grid, occ_other, void, footprint=caster.footprint_w, range_squares=100)
        if aid == "animate_objects":
            return spawn_tiles_for_footprint(caster, self.grid, occ, void, footprint=1, range_squares=24)
        from game_spells_l4_l6 import run_valid_area_origins
        return run_valid_area_origins(self, caster, ability)

    # ------------------------------------------------------------------
    # Main dispatcher (called from GameSession._resolve_ability)
    # ------------------------------------------------------------------

    def _resolve_c5_l4_l6_ability(
        self: GameSession,
        caster: Unit,
        ability,
        targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_l4_l6_ability

        return dispatch_c5_l4_l6_ability(self, caster, ability, targets, aim=aim)

    # ==================================================================
    # LEVEL 4 SPELLS (20)
    # ==================================================================

    def _resolve_aura_of_life(self: GameSession, caster: Unit, ability) -> GameState:
        """Aura of Life (p. 111, rules/SRD_CC_v5.2.pdf)."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        cells = emanation_cells(caster, 6, self.grid)
        area = AreaEffect(
            id=f"aura_of_life:{caster.id}",
            ability_id="aura_of_life",
            source_id=caster.id,
            slot_level=rank,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"radius_squares": 6, "emanation": True, "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "aura_of_life"] + [area]
        if "aura_of_life" not in caster.conditions:
            caster.conditions.append("aura_of_life")
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} radiates Aura of Life (30-ft Emanation): allies gain Necrotic Resistance, HP max protection, and 1-HP recovery from 0 HP.",
        )
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="aura_of_life",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
                tiles=[Vec2(x=x, y=y) for x, y in cells[:36]],
            ),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _resolve_death_ward(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Death Ward (p. 122, rules/SRD_CC_v5.2.pdf)."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._add_status(caster, target, "death_ward", ["death_ward"], rounds=ability.duration_rounds, concentration=False)
        target.timed_conditions["death_ward"] = ability.duration_rounds
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} wards {target.name} with Death Ward (L{rank}, 8 hours).",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="death_ward",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_blight(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Blight (p. 113, rules/SRD_CC_v5.2.pdf): 8d8 (+1d8/slot) Necrotic CON half; Plants auto-fail."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Globe of Invulnerability blocks {caster.name}'s Blight against {target.name}.")
            return self.to_state()
        dice = Dice(self.rng)
        dice_count = 8 + max(0, rank - 4)
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=dice_count, die_sides=8, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 8)
        dc = unit_spell_save_dc(caster, ability.id)
        is_plant = (target.creature_type or "").strip().lower() == "plant"
        if is_plant:
            saved = False
            note = "is a Plant and automatically fails CON save"
        else:
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            saved = save.success
            note = f"saves for half ({save.total} vs DC {dc})" if saved else f"fails CON save ({save.total} vs DC {dc})"
        dmg = raw // 2 if saved else raw
        dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="necrotic", source=caster, spell="blight")
        self._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
            text=f"{caster.name} casts Blight ({dice_count}d8): {target.name} {note} and takes {dealt} Necrotic damage.",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit", damage=dealt,
            impact=ImpactSpec(
                style="column", asset="blight",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_ice_storm(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Ice Storm (pp. 141–142, rules/SRD_CC_v5.2.pdf): 20-ft Cyl, 2d10 (+1d10/slot) Bludg + 4d6 Cold DEX half + 1-round Difficult Terrain."""
        if aim is None:
            raise ValueError("Choose a center point within 300 feet for Ice Storm.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        bludg_dice = 2 + max(0, rank - 4)
        oc_bludg = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=bludg_dice, die_sides=10, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw_bludg = sum(oc_bludg) if oc_bludg is not None else dice.roll(bludg_dice, 10)
        oc_cold = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=4, die_sides=6, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw_cold = sum(oc_cold) if oc_cold is not None else dice.roll(4, 6)
        dc = unit_spell_save_dc(caster, ability.id)
        area = AreaEffect(
            id=f"ice_storm:{caster.id}",
            ability_id="ice_storm",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"non_concentration": True, "difficult_terrain": True, "rounds_left": 2},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "ice_storm"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} unleashes Ice Storm ({bludg_dice}d10={raw_bludg} Bludgeoning + 4d6={raw_cold} Cold); hailstones turn the ground into Difficult Terrain.",
        )
        for target in targets:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            b_dmg = raw_bludg // 2 if save.success else raw_bludg
            c_dmg = raw_cold // 2 if save.success else raw_cold
            dealt = self._l4_l6_hurt(
                target, b_dmg + c_dmg, dice, source=caster, spell="ice_storm",
                components=[(b_dmg, "bludgeoning"), (c_dmg, "cold")],
            )
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Ice Storm: {target.name} {note} ({save.total} vs DC {dc}) and takes {dealt} damage.",
            )
        self._queue_ability_playback(
            caster, targets[0] if targets else caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="column", asset="ice_storm",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells[:36]],
            ),
            target_ids=[t.id for t in targets],
        )
        return self.to_state()

    def _resolve_freedom_of_movement(self: GameSession, caster: Unit, ability, targets: list[Unit]) -> GameState:
        """Freedom of Movement (p. 134, rules/SRD_CC_v5.2.pdf): 1h ignore Difficult Terrain, no Speed drop/Paralyzed/Restrained, Swim Speed."""
        rank = self._spend_l4_l6_cast(caster, ability)
        max_t = 1 + max(0, rank - 4)
        chosen = targets[:max_t]
        for target in chosen:
            self._add_status(
                caster, target, "freedom_of_movement", ["freedom_of_movement"],
                rounds=ability.duration_rounds, concentration=False,
            )
            target.timed_conditions["freedom_of_movement"] = ability.duration_rounds
            # Clear magical Paralyzed / Restrained immediately if present.
            target.conditions = [c for c in target.conditions if c not in {"paralyzed", "restrained"}]
            target.spell_modifiers["freedom_of_movement"] = {
                "ignore_difficult_terrain": True,
                "swim_speed_feet": target.speed_feet,
            }
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(t.name for t in chosen)
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} casts Freedom of Movement on {names} (1 hour; ignores Difficult Terrain, Paralyzed, Restrained, and Speed reduction).",
        )
        self._queue_ability_playback(
            caster, chosen[0], ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="freedom_of_movement",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=chosen[0].position.x, y=chosen[0].position.y),
            ),
            target_ids=[t.id for t in chosen],
        )
        return self.to_state()

    def _resolve_polymorph(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Polymorph (pp. 153–154, rules/SRD_CC_v5.2.pdf): WIS save (if unwilling) -> Beast form + Temp HP = Beast HP."""
        max_cr = _unit_cr_or_level(target)
        eligible_forms = [(fid, prof) for fid, prof in POLYMORPH_BEASTS.items() if prof["cr"] <= max_cr]
        options = [
            DecisionOption(id=fid, label=f"{prof['name']} (CR {prof['cr']}, AC {prof['ac']}, {prof['temp_hp']} Temp HP)")
            for fid, prof in eligible_forms
        ]
        default_form = "giant_ape" if any(f == "giant_ape" for f, _ in eligible_forms) and target.controller == caster.controller else (
            "frog" if target.controller != caster.controller else eligible_forms[-1][0]
        )
        choice, _ = choose(
            caster, "polymorph", "Polymorph",
            f"Choose a Beast form (CR <= {max_cr}) for {target.name} (Skip cancels before spending).",
            options,
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        form_id = choice if choice in POLYMORPH_BEASTS and POLYMORPH_BEASTS[choice]["cr"] <= max_cr else default_form
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Globe of Invulnerability blocks {caster.name}'s Polymorph on {target.name}.")
            return self.to_state()
        unwilling = target.controller != caster.controller
        if unwilling:
            dc = unit_spell_save_dc(caster, ability.id)
            save = resolve_save(
                Dice(self.rng), target=target, score=target.wisdom, dc=dc, ability="WIS",
                source=caster, units=self.units.values(),
            )
            if save.success:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Polymorph ({save.total} vs DC {dc}).",
                )
                return self.to_state()
        prof = POLYMORPH_BEASTS[form_id]
        self._begin_concentration(caster, ability, [target])
        backup = {
            "armor_class": target.armor_class,
            "speed_feet": target.speed_feet,
            "movement_max": target.movement_max,
            "strength": target.strength,
            "dexterity": target.dexterity,
            "constitution": target.constitution,
            "intelligence": target.intelligence,
            "wisdom": target.wisdom,
            "charisma": target.charisma,
            "attack_name": target.attack_name,
            "attack_bonus": target.attack_bonus,
            "damage_dice": target.damage_dice,
            "damage_die": target.damage_die,
            "damage_modifier": target.damage_modifier,
            "damage_type": target.damage_type,
            "range_feet": target.range_feet,
            "size": target.size,
            "form_id": form_id,
            "form_name": prof["name"],
            "caster_id": caster.id,
        }
        target.spell_modifiers["polymorph_backup"] = backup
        target.armor_class = prof["ac"]
        target.speed_feet = prof["speed_feet"]
        target.movement_max = prof["speed_feet"] / 5.0
        target.movement_remaining = min(target.movement_remaining, target.movement_max)
        target.strength = prof["strength"]
        target.dexterity = prof["dexterity"]
        target.constitution = prof["constitution"]
        target.intelligence = prof["intelligence"]
        target.wisdom = prof["wisdom"]
        target.charisma = prof["charisma"]
        target.attack_name = prof["attack_name"]
        target.attack_bonus = prof["attack_bonus"]
        target.damage_dice = prof["damage_dice"]
        target.damage_die = prof["damage_die"]
        target.damage_modifier = prof["damage_modifier"]
        target.damage_type = prof["damage_type"]
        target.range_feet = prof["reach_feet"]
        target.size = prof["size"]
        # SRD 5.2 p. 153: target retains HP and gains Temp HP equal to Beast's HP.
        target.temp_hp = int(prof["temp_hp"])
        self._add_status(caster, target, "polymorph", ["polymorphed"], rounds=ability.duration_rounds, concentration=True)
        self._push_log(
            "spell", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} transforms {target.name} into a {prof['name']} (AC {prof['ac']}, +{prof['temp_hp']} Temp HP)!",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="polymorph",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _revert_polymorph(self: GameSession, target: Unit) -> None:
        backup = target.spell_modifiers.pop("polymorph_backup", None)
        if isinstance(backup, dict):
            for field in (
                "armor_class", "speed_feet", "movement_max", "strength", "dexterity",
                "constitution", "intelligence", "wisdom", "charisma", "attack_name",
                "attack_bonus", "damage_dice", "damage_die", "damage_modifier",
                "damage_type", "range_feet", "size",
            ):
                if field in backup:
                    setattr(target, field, backup[field])
        target.temp_hp = 0
        remove_status(target, spell="polymorph")
        target.conditions = [c for c in target.conditions if c != "polymorphed"]
        self._push_log("buff", actor=target.name, attack_name="Polymorph", text=f"{target.name} reverts from Polymorph to its true form.")

    def _resolve_arcane_eye(self: GameSession, caster: Unit, ability) -> GameState:
        """Arcane Eye (p. 110, rules/SRD_CC_v5.2.pdf): invisible hovering sensor with 30-ft Darkvision."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        caster.spell_modifiers["arcane_eye"] = {"active": True, "slot_level": rank, "darkvision_feet": 30}
        if "arcane_eye" not in caster.conditions:
            caster.conditions.append("arcane_eye")
        # Reveals concealed/hidden enemies within 30 ft in combat.
        revealed: list[str] = []
        for foe in self.units.values():
            if foe.controller != caster.controller and foe.controller != "scenery" and foe.hp > 0 and not foe.dead:
                if _min_cell_dist(caster, foe) <= 6 and foe.stealth_dc is not None:
                    if caster.id not in foe.revealed_to:
                        foe.revealed_to.append(caster.id)
                    revealed.append(foe.name)
        self._disarm()
        self.show_deployment_zone = False
        extra = f" Spotted: {', '.join(revealed)}." if revealed else ""
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} conjures an invisible Arcane Eye (30-ft Darkvision, 1 hour).{extra}",
        )
        return self.to_state()

    def _resolve_charm_monster(self: GameSession, caster: Unit, ability, targets: list[Unit]) -> GameState:
        """Charm Monster (pp. 114–115, rules/SRD_CC_v5.2.pdf): 30 ft, 1h WIS save (Adv in combat), +1 target/slot."""
        rank = self._spend_l4_l6_cast(caster, ability)
        max_t = 1 + max(0, rank - 4)
        chosen = targets[:max_t]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        affected: list[Unit] = []
        for target in chosen:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            if "charmed" in target.condition_immunities:
                self._push_log("check", actor=target.name, text=f"{target.name} is immune to Charmed.")
                continue
            # SRD p. 115: target has Advantage on the WIS save if you or your allies are fighting it.
            save = resolve_save(
                dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                advantage=True, condition="charmed", source=caster, units=self.units.values(),
            )
            if not save.success:
                self._add_status(
                    caster, target, "charm_monster", ["charm_monster", "charmed"],
                    rounds=ability.duration_rounds, concentration=False,
                )
                target.timed_conditions["charm_monster"] = ability.duration_rounds
                target.spell_modifiers["charm_monster"] = {"caster_id": caster.id, "caster_side": caster.controller}
                affected.append(target)
                self._push_log(
                    "save", actor=caster.name, target=target.name, attack_name=ability.label,
                    text=f"{target.name} fails WIS save with Advantage ({save.total} vs DC {dc}) and is Charmed by {caster.name}!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Charm Monster ({save.total} vs DC {dc}).",
                )
        self._queue_ability_playback(
            caster, chosen[0], ability=ability, outcome="hit" if affected else "miss",
            impact=ImpactSpec(
                style="buff", asset="charm_monster",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=chosen[0].position.x, y=chosen[0].position.y),
            ),
            target_ids=[u.id for u in affected],
        )
        return self.to_state()

    def _resolve_banishment(self: GameSession, caster: Unit, ability, targets: list[Unit]) -> GameState:
        """Banishment (p. 112, rules/SRD_CC_v5.2.pdf): 30 ft, Conc 1m CHA save -> banished off-grid & Incapacitated."""
        rank = self._spend_l4_l6_cast(caster, ability)
        max_t = 1 + max(0, rank - 4)
        chosen = targets[:max_t]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        banished: list[Unit] = []
        for target in chosen:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(
                dice, target=target, score=target.charisma, dc=dc, ability="CHA",
                source=caster, units=self.units.values(),
            )
            if not save.success:
                banished.append(target)
                self._push_log(
                    "save", actor=caster.name, target=target.name, attack_name=ability.label,
                    text=f"{target.name} fails CHA save ({save.total} vs DC {dc}) and is banished to a harmless demiplane!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Banishment ({save.total} vs DC {dc}).",
                )
        if banished:
            self._begin_concentration(caster, ability, banished)
            saved_records: dict[str, dict] = {}
            for unit in banished:
                saved_records[unit.id] = {
                    "x": unit.position.x,
                    "y": unit.position.y,
                    "extraplanar": (unit.creature_type or "").lower() in BANISHMENT_EXTRAPROPER_TYPES,
                }
                self._add_status(
                    caster, unit, "banishment", ["banished", "incapacitated"],
                    rounds=ability.duration_rounds, concentration=True,
                )
                unit.spell_modifiers["banished_from"] = saved_records[unit.id]
                # Remove off-grid (negative coordinates) until Concentration ends.
                unit.position = _vec3(-10, -10)
            caster.spell_modifiers["banishment_targets"] = saved_records
        return self.to_state()

    def _restore_banished_units(self: GameSession, caster: Unit, *, full_duration_elapsed: bool = False) -> None:
        records = caster.spell_modifiers.pop("banishment_targets", None)
        if not isinstance(records, dict):
            return
        occ = {c for u in self.units.values() if u.hp > 0 and not u.dead and u.position.x >= 0 for c in u.occupied_cells()}
        for uid, info in records.items():
            unit = self.units.get(uid)
            if unit is None:
                continue
            remove_status(unit, spell="banishment", source=caster.id)
            unit.conditions = [c for c in unit.conditions if c not in {"banished", "incapacitated"}]
            unit.spell_modifiers.pop("banished_from", None)
            if full_duration_elapsed and info.get("extraplanar"):
                unit.dead = True
                self._push_log("spell", actor=unit.name, attack_name="Banishment",
                               text=f"{unit.name} remains permanently banished to its home plane!")
                continue
            rx, ry = int(info.get("x", 0)), int(info.get("y", 0))
            dest = (rx, ry)
            if dest in occ or not self.grid.is_walkable(rx, ry):
                candidates = [
                    (x, y)
                    for x in range(self.grid.width) for y in range(self.grid.height)
                    if (x, y) not in occ and self.grid.is_walkable(x, y)
                ]
                if candidates:
                    dest = min(candidates, key=lambda p: chebyshev_distance(p, (rx, ry)))
            unit.position = _vec3(dest[0], dest[1])
            occ.add(dest)
            self._push_log("spell", actor=unit.name, attack_name="Banishment",
                           text=f"{unit.name} reappears from Banishment at ({dest[0]}, {dest[1]}).")

    def _resolve_black_tentacles(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Black Tentacles (p. 113, rules/SRD_CC_v5.2.pdf): 20-ft sq Conc 1m Difficult Terrain, STR save 3d6 Bludg + Restrained."""
        if aim is None:
            raise ValueError("Choose a center point within 90 feet for Black Tentacles.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = cube_cells((aim.x, aim.y), 4, self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"black_tentacles:{caster.id}",
            ability_id="black_tentacles",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"difficult_terrain": True, "hit_this_turn": [], "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "black_tentacles"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons squirming Black Tentacles (20-ft square Difficult Terrain).",
        )
        self._trigger_black_tentacles_area(caster, area, cast_turn=True)
        return self.to_state()

    def _trigger_black_tentacles_area(
        self: GameSession,
        caster: Unit,
        area: AreaEffect,
        *,
        only_unit: Unit | None = None,
        cast_turn: bool = False,
    ) -> None:
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        dc = unit_spell_save_dc(caster, "black_tentacles")
        dice = Dice(self.rng)
        bt_ab = None
        if cast_turn and hasattr(self, "_tier4_apply_overchannel"):
            from srd.abilities import get_ability
            bt_ab = get_ability("black_tentacles")
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if target is None or target.hp <= 0 or target.dead or target.controller == "scenery" or target.id in hit_ids:
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(dice, target=target, score=target.strength, dc=dc, ability="STR",
                                source=caster, units=self.units.values())
            if not save.success:
                oc_faces = (
                    self._tier4_apply_overchannel(
                        caster, bt_ab, dice, dice_count=3, die_sides=6, slot_level=int(area.slot_level or 4),
                    )
                    if bt_ab is not None
                    else None
                )
                raw = sum(oc_faces) if oc_faces is not None else dice.roll(3, 6)
                dealt = self._l4_l6_hurt(target, raw, dice, damage_type="bludgeoning", source=caster, spell="black_tentacles")
                if "freedom_of_movement" not in target.conditions and "restrained" not in target.condition_immunities:
                    self._add_status(
                        caster, target, "black_tentacles", ["black_tentacles", "restrained"],
                        rounds=int(area.meta.get("rounds_left", 10)), concentration=True,
                    )
                    target.spell_modifiers["black_tentacles"] = {"caster_id": caster.id, "dc": dc}
                self._push_log(
                    "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Black Tentacles",
                    text=f"Black Tentacles grabs {target.name} ({save.total} vs DC {dc}): {dealt} Bludgeoning damage and Restrained!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name="Black Tentacles",
                    text=f"{target.name} avoids Black Tentacles ({save.total} vs DC {dc}).",
                )
        area.meta["hit_this_turn"] = hit_ids

    def _resolve_black_tentacles_escape(self: GameSession, actor: Unit, ability) -> GameState:
        """Black Tentacles (p. 113): Action Strength (Athletics) check vs spell DC to end Restrained."""
        if "black_tentacles" not in actor.conditions:
            raise ValueError("You are not Restrained by Black Tentacles.")
        meta = actor.spell_modifiers.get("black_tentacles") or {}
        dc = int(meta.get("dc", 15))
        self._consume_action(actor, magic=False)
        dice = Dice(self.rng)
        bonus = ability_modifier(actor.strength) + (actor.proficiency_bonus if "athletics" in actor.skills else 0)
        roll = dice.roll(1, 20) + bonus
        self._disarm()
        if roll >= dc:
            remove_status(actor, spell="black_tentacles")
            actor.conditions = [c for c in actor.conditions if c not in {"black_tentacles", "restrained"}]
            actor.spell_modifiers.pop("black_tentacles", None)
            self._push_log("check", actor=actor.name, attack_name=ability.label,
                           text=f"{actor.name} tears free of Black Tentacles (Athletics {roll} vs DC {dc})!")
        else:
            self._push_log("check", actor=actor.name, attack_name=ability.label,
                           text=f"{actor.name} fails to break free of Black Tentacles (Athletics {roll} vs DC {dc}).")
        return self.to_state()

    def _resolve_confusion(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Confusion (p. 117, rules/SRD_CC_v5.2.pdf): 10-ft (+5 ft/slot) Sphere Conc 1m WIS -> d10 behavior table."""
        if aim is None:
            raise ValueError("Choose a center point within 90 feet for Confusion.")
        rank = self._spend_l4_l6_cast(caster, ability)
        radius = 2 + max(0, rank - 4)
        cells = sphere_cells((aim.x, aim.y), radius, self.grid)
        cell_set = set(cells)
        candidates = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        affected: list[Unit] = []
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} casts Confusion ({radius * 5}-ft radius).")
        for target in candidates:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                                source=caster, units=self.units.values())
            if not save.success:
                affected.append(target)
                self._add_status(caster, target, "confusion", ["confused"], rounds=ability.duration_rounds, concentration=True)
                target.bonus_available = False
                target.reaction_available = False
                target.spell_modifiers["confusion"] = {"caster_id": caster.id, "dc": dc}
                self._push_log(
                    "save", actor=caster.name, target=target.name, attack_name=ability.label,
                    text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Confused!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Confusion ({save.total} vs DC {dc}).",
                )
        if affected:
            self._begin_concentration(caster, ability, affected)
        return self.to_state()

    def _apply_confusion_turn_start(self: GameSession, unit: Unit) -> None:
        """Confusion d10 behavior table (p. 117, rules/SRD_CC_v5.2.pdf)."""
        if "confused" not in unit.conditions or unit.hp <= 0 or unit.dead:
            return
        unit.bonus_available = False
        unit.reaction_available = False
        dice = Dice(self.rng)
        d10 = dice.roll(1, 10)
        if d10 == 1:
            unit.action_available = False
            d4 = dice.roll(1, 4)
            dirs = {1: (0, -1, "north"), 2: (1, 0, "east"), 3: (0, 1, "south"), 4: (-1, 0, "west")}
            dx, dy, name = dirs[d4]
            steps = int(unit.movement_remaining)
            occ = {c for u in self.units.values() if u.id != unit.id and u.hp > 0 and not u.dead for c in u.occupied_cells()}
            cx, cy = unit.position.x, unit.position.y
            for _ in range(steps):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.grid.width and 0 <= ny < self.grid.height and self.grid.is_walkable(nx, ny) and (nx, ny) not in occ:
                    cx, cy = nx, ny
                else:
                    break
            unit.position = _vec3(cx, cy)
            unit.movement_remaining = 0
            self._push_log("check", actor=unit.name, attack_name="Confusion",
                           text=f"Confusion (d10=1): {unit.name} wanders {name} to ({cx}, {cy}) and takes no action.")
        elif 2 <= d10 <= 6:
            unit.action_available = False
            unit.movement_remaining = 0
            self._push_log("check", actor=unit.name, attack_name="Confusion",
                           text=f"Confusion (d10={d10}): {unit.name} neither moves nor takes actions.")
        elif 7 <= d10 <= 8:
            unit.movement_remaining = 0
            unit.action_available = False
            adjacent = [
                u for u in self.units.values()
                if u.id != unit.id and u.hp > 0 and not u.dead and u.controller != "scenery"
                and _min_cell_dist(unit, u) <= 1
            ]
            if adjacent:
                victim = adjacent[0]
                raw = max(1, dice.roll(max(1, unit.damage_dice), max(4, unit.damage_die)) + unit.damage_modifier)
                dealt = self._l4_l6_hurt(victim, raw, dice, damage_type=unit.damage_type or "bludgeoning", source=unit)
                self._push_log("damage", actor=unit.name, target=victim.name, damage=dealt, attack_name="Confusion",
                               text=f"Confusion (d10={d10}): {unit.name} lashes out at {victim.name} for {dealt} damage!")
            else:
                self._push_log("check", actor=unit.name, attack_name="Confusion",
                               text=f"Confusion (d10={d10}): no creature within reach; {unit.name} takes no action.")
        else:
            self._push_log("check", actor=unit.name, attack_name="Confusion",
                           text=f"Confusion (d10={d10}): {unit.name} acts normally this turn.")
        meta = dict(unit.spell_modifiers.get("confusion") or {})
        meta["last_d10"] = d10
        unit.spell_modifiers["confusion"] = meta

    def _resolve_dimension_door(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Dimension Door (pp. 123–124, rules/SRD_CC_v5.2.pdf): 500-ft teleport self + optional adjacent willing ally."""
        if aim is None:
            raise ValueError("Choose a destination tile within 500 feet for Dimension Door.")
        dest = (aim.x, aim.y)
        if not (0 <= dest[0] < self.grid.width and 0 <= dest[1] < self.grid.height):
            raise ValueError("Destination is outside the battlefield.")
        if chebyshev_distance((caster.position.x, caster.position.y), dest) > 100:
            raise ValueError("Destination is beyond 500 feet.")
        # Optional adjacent willing ally
        adj_allies = [
            u for u in self.units.values()
            if u.id != caster.id and u.controller == caster.controller and u.hp > 0 and not u.dead
            and _min_cell_dist(caster, u) <= 1
        ]
        companion: Unit | None = None
        if adj_allies:
            opts = [DecisionOption(id="none", label="Teleport alone")] + [
                DecisionOption(id=u.id, label=f"Bring {u.name}") for u in adj_allies
            ]
            choice, _ = choose(caster, "dimension_door_ally", "Dimension Door", "Bring an adjacent willing ally?", opts)
            if choice not in {"skip", "none"}:
                companion = self.units.get(choice)
        self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        from game_spells_l7_l9 import check_teleport_blocked
        tp_blocked = check_teleport_blocked(self, caster, dest)
        if tp_blocked:
            self._push_log("spell", actor=caster.name, attack_name=ability.label, text=tp_blocked)
            return self.to_state()
        occ = {c for u in self.units.values() if u.id != caster.id and (companion is None or u.id != companion.id) and u.hp > 0 and not u.dead for c in u.occupied_cells()}
        # SRD p. 124: arriving in an occupied/blocked space deals 4d6 Force to travelers and teleport fails!
        if dest in occ or not self.grid.is_walkable(dest[0], dest[1]):
            dice = Dice(self.rng)
            raw = dice.roll(4, 6)
            self._l4_l6_hurt(caster, raw, dice, damage_type="force", source=caster, spell="dimension_door")
            if companion is not None:
                self._l4_l6_hurt(companion, dice.roll(4, 6), dice, damage_type="force", source=caster, spell="dimension_door")
            self._push_log("damage", actor=caster.name, attack_name=ability.label,
                           text=f"Dimension Door destination ({dest[0]}, {dest[1]}) is obstructed! Travelers take Force mishap damage and remain in place.")
            return self.to_state()
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        caster.position = _vec3(dest[0], dest[1])
        occ.add(dest)
        moved_ids = [caster.id]
        if companion is not None:
            adj_dests = [
                (dest[0] + dx, dest[1] + dy)
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                if (dx or dy) and 0 <= dest[0] + dx < self.grid.width and 0 <= dest[1] + dy < self.grid.height
                and (dest[0] + dx, dest[1] + dy) not in occ and self.grid.is_walkable(dest[0] + dx, dest[1] + dy)
            ]
            if adj_dests:
                companion.position = _vec3(adj_dests[0][0], adj_dests[0][1])
                moved_ids.append(companion.id)
        extra = f" with {companion.name}" if companion is not None and companion.id in moved_ids else ""
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} teleports{extra} via Dimension Door to ({dest[0]}, {dest[1]}).")
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="dimension_door", origin=origin, target=aim),
            target_ids=moved_ids,
        )
        return self.to_state()

    def _resolve_fire_shield(self: GameSession, caster: Unit, ability) -> GameState:
        """Fire Shield (p. 132, rules/SRD_CC_v5.2.pdf): Self 10m no Conc, Warm (Cold Res + 2d8 Fire) or Chill (Fire Res + 2d8 Cold)."""
        choice, _ = choose(
            caster, "fire_shield", "Fire Shield",
            "Choose Warm Shield or Chill Shield (Skip cancels before spending).",
            [DecisionOption(id=k, label=lbl) for k, lbl in FIRE_SHIELD_MODES],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        mode = choice if choice in {"warm", "chill"} else "warm"
        self._spend_l4_l6_cast(caster, ability)
        self._add_status(caster, caster, "fire_shield", ["fire_shield"], rounds=ability.duration_rounds, concentration=False)
        caster.timed_conditions["fire_shield"] = ability.duration_rounds
        caster.spell_modifiers["fire_shield"] = {
            "mode": mode,
            "resistance": "cold" if mode == "warm" else "fire",
            "backlash_type": "fire" if mode == "warm" else "cold",
        }
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} raises a {mode.title()} Fire Shield (10 min, no Concentration).",
        )
        return self.to_state()

    def _resolve_greater_invisibility(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Greater Invisibility (p. 137, rules/SRD_CC_v5.2.pdf): Touch Conc 1m Invisible that persists through attacks/spells."""
        self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [target])
        self._add_status(
            caster, target, "greater_invisibility", ["greater_invisibility", "invisible"],
            rounds=ability.duration_rounds, concentration=True,
        )
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} casts Greater Invisibility on {target.name} (persists through attacks and spells).",
        )
        return self.to_state()

    def _resolve_guardian_of_faith(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Guardian of Faith (p. 137, rules/SRD_CC_v5.2.pdf): 30 ft 8h no Conc Large guardian, 20 Radiant DEX half within 10 ft, 60 total cap."""
        if aim is None:
            raise ValueError("Choose an unoccupied 2x2 space within 30 feet for Guardian of Faith.")
        valid = self._c5_l4_l6_valid_area_origins(caster, ability) or []
        origin = (aim.x, aim.y)
        if origin not in valid:
            raise ValueError("That 2x2 space is occupied or beyond 30 feet.")
        rank = self._spend_l4_l6_cast(caster, ability)
        # Guardian occupies 2x2, threatens all cells within 10 ft (2 squares) of its footprint.
        fp = [(origin[0] + ox, origin[1] + oy) for ox in range(2) for oy in range(2)]
        zone = [
            (x, y)
            for x in range(self.grid.width) for y in range(self.grid.height)
            if min(chebyshev_distance((x, y), cell) for cell in fp) <= 2
        ]
        area = AreaEffect(
            id=f"guardian_of_faith:{caster.id}",
            ability_id="guardian_of_faith",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in zone],
            meta={
                "non_concentration": True,
                "footprint": [[x, y] for x, y in fp],
                "damage_remaining": 60,
                "hit_this_turn": [],
                "rounds_left": ability.duration_rounds,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "guardian_of_faith"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} conjures a Large Guardian of Faith at ({origin[0]}, {origin[1]}) (60 Radiant damage capacity, 8 hours).",
        )
        return self.to_state()

    def _trigger_guardian_of_faith(self: GameSession, caster: Unit, area: AreaEffect, target: Unit) -> None:
        if target.controller == caster.controller or target.controller == "scenery" or target.hp <= 0 or target.dead:
            return
        pool = int(area.meta.get("damage_remaining", 0))
        if pool <= 0:
            return
        hit_ids = list(area.meta.get("hit_this_turn", []))
        if target.id in hit_ids:
            return
        if not ({(t.x, t.y) for t in area.tiles} & set(target.occupied_cells())):
            return
        hit_ids.append(target.id)
        area.meta["hit_this_turn"] = hit_ids
        dc = unit_spell_save_dc(caster, "guardian_of_faith")
        dice = Dice(self.rng)
        save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                            source=caster, units=self.units.values())
        raw = 10 if save.success else 20
        applied = min(raw, pool)
        dealt = self._l4_l6_hurt(target, applied, dice, damage_type="radiant", source=caster, spell="guardian_of_faith")
        area.meta["damage_remaining"] = max(0, pool - applied)
        note = "saves for half" if save.success else "fails DEX save"
        self._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Guardian of Faith",
            text=f"Guardian of Faith strikes {target.name} ({note}, {save.total} vs DC {dc}) for {dealt} Radiant damage ({area.meta['damage_remaining']} pool left).",
        )
        if area.meta["damage_remaining"] <= 0:
            caster.area_effects = [a for a in caster.area_effects if a.id != area.id]
            self._push_log("spell", actor=caster.name, attack_name="Guardian of Faith",
                           text="Guardian of Faith has dealt 60 total damage and vanishes.")

    def _resolve_phantasmal_killer(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Phantasmal Killer (p. 152, rules/SRD_CC_v5.2.pdf): 120 ft Conc 1m WIS -> 4d10 (+1d10/slot) Psychic + Disadv on checks/attacks; half & ends on pass."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Globe of Invulnerability blocks Phantasmal Killer on {target.name}.")
            return self.to_state()
        dice = Dice(self.rng)
        dice_count = 4 + max(0, rank - 4)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                            source=caster, units=self.units.values())
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=dice_count, die_sides=10, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 10)
        dmg = raw // 2 if save.success else raw
        dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="psychic", source=caster, spell="phantasmal_killer")
        if not save.success and target.hp > 0 and not target.dead:
            self._begin_concentration(caster, ability, [target])
            self._add_status(
                caster, target, "phantasmal_killer", ["phantasmal_killer"],
                rounds=ability.duration_rounds, concentration=True,
            )
            target.spell_modifiers["phantasmal_killer"] = {
                "caster_id": caster.id,
                "slot_level": rank,
                "disadvantage_attacks_and_checks": True,
            }
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Phantasmal Killer: {target.name} fails WIS save ({save.total} vs DC {dc}), takes {dealt} Psychic damage, and has Disadvantage on attacks and checks!",
            )
        elif not save.success:
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Phantasmal Killer: {target.name} fails WIS save ({save.total} vs DC {dc}), takes {dealt} Psychic damage and drops.",
            )
        else:
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Phantasmal Killer: {target.name} saves ({save.total} vs DC {dc}) for half ({dealt} Psychic) and the spell ends.",
            )
        return self.to_state()

    def _resolve_resilient_sphere(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Resilient Sphere (p. 158, rules/SRD_CC_v5.2.pdf): 30 ft Conc 1m DEX (if unwilling), Large or smaller enclosed & impervious."""
        if (target.size or "medium").lower() in {"huge", "gargantuan"}:
            raise ValueError("Resilient Sphere can only enclose a Large or smaller creature.")
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            return self.to_state()
        if target.controller != caster.controller:
            dc = unit_spell_save_dc(caster, ability.id)
            save = resolve_save(Dice(self.rng), target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            if save.success:
                self._push_log("check", actor=target.name, attack_name=ability.label,
                               text=f"{target.name} dodges Resilient Sphere ({save.total} vs DC {dc}).")
                return self.to_state()
        self._begin_concentration(caster, ability, [target])
        self._add_status(caster, target, "resilient_sphere", ["resilient_sphere"], rounds=ability.duration_rounds, concentration=True)
        target.spell_modifiers["resilient_sphere"] = {"caster_id": caster.id, "half_speed_rolling": True}
        self._push_log(
            "spell", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} encloses {target.name} inside an impervious Resilient Sphere (half Speed rolling; no effects pass through).",
        )
        return self.to_state()

    def _resolve_stoneskin(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Stoneskin (p. 165, rules/SRD_CC_v5.2.pdf): Touch Conc 1h Resistance to Bludgeoning, Piercing, and Slashing damage."""
        self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [target])
        self._add_status(caster, target, "stoneskin", ["stoneskin"], rounds=ability.duration_rounds, concentration=True)
        target.spell_modifiers["stoneskin"] = {"resistances": ["bludgeoning", "piercing", "slashing"]}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} hardens {target.name} with Stoneskin (Resistance to Bludgeoning, Piercing, and Slashing damage).",
        )
        return self.to_state()

    def _resolve_vitriolic_sphere(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Vitriolic Sphere (p. 172, rules/SRD_CC_v5.2.pdf): 150 ft 20-ft Sphere DEX: 10d4 (+2d4/slot) Acid + 5d4 next turn end on fail."""
        if aim is None:
            raise ValueError("Choose a point within 150 feet for Vitriolic Sphere.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        init_dice = 10 + 2 * max(0, rank - 4)
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=init_dice, die_sides=4, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(init_dice, 4)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} hurls Vitriolic Sphere ({init_dice}d4 = {raw} Acid).",
        )
        for target in targets:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="acid", source=caster, spell="vitriolic_sphere")
            if not save.success and target.hp > 0 and not target.dead:
                if "vitriolic_sphere_burn" not in target.conditions:
                    target.conditions.append("vitriolic_sphere_burn")
                target.spell_modifiers["vitriolic_sphere_burn"] = {"caster_id": caster.id}
            note = ("saves for half" if save.success
                    else "fails DEX save (+5d4 Acid next turn)" if "vitriolic_sphere_burn" in target.conditions
                    else "fails DEX save")
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Vitriolic Sphere: {target.name} {note} ({save.total} vs DC {dc}) and takes {dealt} Acid damage.",
            )
        return self.to_state()

    def _resolve_wall_of_fire(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Wall of Fire (p. 172, rules/SRD_CC_v5.2.pdf): 60-ft line or 20-ft ring Conc 1m, 5d8 (+1d8/slot) Fire + 10-ft hot side."""
        if aim is None:
            raise ValueError("Choose an anchor point within 120 feet for Wall of Fire.")
        choice, _ = choose(
            caster, "wall_of_fire", "Wall of Fire",
            "Choose wall shape and hot side (Skip cancels before spending).",
            [
                DecisionOption(id="ew:north", label="60-ft East-West Wall (hot North)"),
                DecisionOption(id="ew:south", label="60-ft East-West Wall (hot South)"),
                DecisionOption(id="ns:east", label="60-ft North-South Wall (hot East)"),
                DecisionOption(id="ns:west", label="60-ft North-South Wall (hot West)"),
                DecisionOption(id="ring:inside", label="20-ft Ring (hot Inside)"),
                DecisionOption(id="ring:outside", label="20-ft Ring (hot Outside)"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        shape, hot_side = (choice.split(":", 1) if ":" in choice else ("ew", "north"))
        rank = self._spend_l4_l6_cast(caster, ability)
        if shape == "ring":
            wall_tiles = wall_ring_cells((aim.x, aim.y), 2, self.grid)
        else:
            wall_tiles = wall_line_cells((aim.x, aim.y), 12, shape, self.grid)
        hot_tiles = hot_side_cells(wall_tiles, hot_side, 2, self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"wall_of_fire:{caster.id}",
            ability_id="wall_of_fire",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in wall_tiles],
            meta={
                "opaque": True,
                "hot_side": hot_side,
                "hot_tiles": [[x, y] for x, y in hot_tiles],
                "slot_level": rank,
                "hit_this_turn": [],
                "rounds_left": ability.duration_rounds,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wall_of_fire"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} raises a Wall of Fire.")
        dice = Dice(self.rng)
        dice_count = 5 + max(0, rank - 4)
        dc = unit_spell_save_dc(caster, ability.id)
        wall_set = set(wall_tiles)
        for target in list(self.units.values()):
            if target.hp <= 0 or target.dead or target.controller == "scenery":
                continue
            if not (wall_set & set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            oc_faces = (
                self._tier4_apply_overchannel(caster, ability, dice, dice_count=dice_count, die_sides=8, slot_level=rank)
                if hasattr(self, "_tier4_apply_overchannel")
                else None
            )
            raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 8)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="fire", source=caster, spell="wall_of_fire")
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Wall of Fire erupts under {target.name} ({save.total} vs DC {dc}) for {dealt} Fire damage.",
            )
        return self.to_state()

    def _trigger_wall_of_fire_burn(self: GameSession, caster: Unit, area: AreaEffect, target: Unit, *, hot_side_counts: bool) -> None:
        if target.hp <= 0 or target.dead or target.controller == "scenery":
            return
        wall_set = {(t.x, t.y) for t in area.tiles}
        hot_set = {(int(p[0]), int(p[1])) for p in area.meta.get("hot_tiles", [])}
        zone = hot_set if hot_side_counts else wall_set
        if not (zone & set(target.occupied_cells())):
            return
        hit_ids = list(area.meta.get("hit_this_turn", []))
        if target.id in hit_ids:
            return
        hit_ids.append(target.id)
        area.meta["hit_this_turn"] = hit_ids
        rank = int(area.meta.get("slot_level", 4))
        dice_count = 5 + max(0, rank - 4)
        dice = Dice(self.rng)
        raw = dice.roll(dice_count, 8)
        dealt = self._l4_l6_hurt(target, raw, dice, damage_type="fire", source=caster, spell="wall_of_fire")
        self._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Wall of Fire",
            text=f"Wall of Fire sears {target.name} for {dealt} Fire damage.",
        )

    # ==================================================================
    # LEVEL 5 SPELLS (18)
    # ==================================================================

    def _resolve_greater_restoration(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Greater Restoration (p. 137, rules/SRD_CC_v5.2.pdf): removes Exhaustion, Charmed/Petrified, curse, ability reduction, or HP max reduction."""
        options: list[DecisionOption] = []
        if target.hp_max_reduction > 0:
            options.append(DecisionOption(id="hp_max", label=f"Restore HP maximum (+{target.hp_max_reduction})"))
        if target.feature_uses.get("exhaustion", 0) > 0 or "exhaustion" in target.conditions:
            options.append(DecisionOption(id="exhaustion", label="Remove 1 Exhaustion level"))
        if any(c in target.conditions for c in ("charmed", "petrified")):
            options.append(DecisionOption(id="condition", label="End Charmed or Petrified"))
        if any(e.get("spell") == "contact_other_plane" for e in target.status_sources):
            options.append(DecisionOption(id="contact", label="Mend the mind broken by Contact Other Plane"))
        if "befuddlement" in target.conditions or "befuddled" in target.conditions:
            options.append(DecisionOption(id="befuddlement", label="End Befuddlement"))
        if any(c in target.conditions for c in ("bestow_curse", "cursed")):
            options.append(DecisionOption(id="curse", label="Remove curse"))
        if isinstance(target.spell_modifiers.get("ability_reductions"), dict) and target.spell_modifiers["ability_reductions"]:
            options.append(DecisionOption(id="ability", label="Restore reduced ability score"))
        memories = target.spell_modifiers.get("modified_memories")
        if isinstance(memories, dict) and any(
            isinstance(m, dict) and m.get("active") for m in memories.values()
        ):
            options.append(DecisionOption(id="memory", label="Restore modified memory"))
        if not options:
            raise ValueError(f"{target.name} has no Exhaustion, curse, condition, ability, or HP-max reduction to cure.")
        if len(options) == 1:
            chosen = options[0].id
        else:
            chosen, _ = choose(caster, "greater_restoration", "Greater Restoration",
                               f"Choose one effect to remove from {target.name}.", options)
            if chosen == "skip":
                self._disarm()
                return self.to_state()
        self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if chosen == "hp_max":
            restored = target.hp_max_reduction
            target.hp_max += restored
            target.hp_max_reduction = 0
            detail = f"restores {target.name}'s Hit Point maximum by +{restored} (now {target.hp_max})"
        elif chosen == "exhaustion":
            cur = int(target.feature_uses.get("exhaustion", 1))
            nxt = max(0, cur - 1)
            if nxt:
                target.feature_uses["exhaustion"] = nxt
            else:
                target.feature_uses.pop("exhaustion", None)
                target.conditions = [c for c in target.conditions if c != "exhaustion"]
            detail = f"reduces {target.name}'s Exhaustion by 1 level"
        elif chosen == "condition":
            for c in ("charmed", "petrified"):
                if c in target.conditions:
                    target.conditions = [x for x in target.conditions if x != c]
            target.status_sources = [
                e for e in target.status_sources
                if not (set(e.get("conditions", [])) & {"charmed", "petrified"})
            ]
            if not any(
                e.get("spell") in {"flesh_to_stone", "flesh_to_stone_permanent"}
                for e in target.status_sources
            ):
                target.spell_modifiers.pop("flesh_to_stone", None)
            sync_status(target)
            detail = f"clears Charmed/Petrified from {target.name}"
        elif chosen == "contact":
            remove_status(target, spell="contact_other_plane")
            detail = f"mends {target.name}'s mind"
        elif chosen == "befuddlement":
            remove_status(target, spell="befuddlement")
            target.conditions = [c for c in target.conditions if c not in {"befuddlement", "befuddled"}]
            target.spell_modifiers.pop("befuddlement", None)
            sync_status(target)
            detail = f"ends Befuddlement on {target.name}"
        elif chosen == "curse":
            remove_status(target, spell="bestow_curse")
            target.conditions = [c for c in target.conditions if c not in {"bestow_curse", "cursed"}]
            target.spell_modifiers.pop("bestow_curse", None)
            detail = f"lifts the curse from {target.name}"
        elif chosen == "memory":
            from game_spells_l4_l6.modify_memory import restore_unit_memory

            memories = target.spell_modifiers.get("modified_memories") or {}
            for event_id, mem in list(memories.items()):
                if isinstance(mem, dict) and mem.get("active"):
                    restore_unit_memory(target, str(event_id), spell_id="greater_restoration")
            detail = f"restores {target.name}'s true memories"
        else:
            reds = target.spell_modifiers.pop("ability_reductions", {})
            for ab_attr, delta in reds.items():
                if hasattr(target, ab_attr):
                    setattr(target, ab_attr, int(getattr(target, ab_attr)) + int(delta))
            detail = f"restores {target.name}'s reduced ability scores"
        self._push_log("heal", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{caster.name} casts Greater Restoration and {detail}.")
        return self.to_state()

    def _resolve_mass_cure_wounds(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Mass Cure Wounds (p. 147, rules/SRD_CC_v5.2.pdf): 30-ft Sphere, <=6 allies heal 5d8 (+1d8/slot) + mod."""
        if aim is None:
            raise ValueError("Choose a center point within 60 feet for Mass Cure Wounds.")
        cells = sphere_cells((aim.x, aim.y), 6, self.grid)
        cell_set = set(cells)
        from srd.spells_l4_l6.magic_jar import soul_only
        allies = [
            u for u in self.units.values()
            if u.controller == caster.controller and not u.dead and u.hp < u.hp_max and not soul_only(u)
            and "healing_blocked" not in u.conditions
            and cell_set & set(u.occupied_cells())
        ][:6]
        if not allies:
            raise ValueError("No injured allies within the 30-foot Sphere.")
        rank = self._spend_l4_l6_cast(caster, ability)
        dice = Dice(self.rng)
        dice_count = 5 + max(0, rank - 5)
        mod = spellcasting_modifier(caster)
        disciple = (2 + rank) if is_subclass(caster, "cleric", "life_domain") else 0
        raw_base = dice.roll(dice_count, 8) + mod + disciple
        self._disarm()
        self.show_deployment_zone = False
        healed_other = False
        for ally in allies:
            amount = (dice_count * 8 + mod + disciple) if "beacon_of_hope" in ally.conditions else raw_base
            was_down = ally.hp <= 0
            gained = min(amount, max(0, ally.hp_max - max(0, ally.hp)))
            ally.hp = min(ally.hp_max, max(0, ally.hp) + gained)
            if was_down and ally.hp > 0:
                self._stand_up(ally)
            if ally.id != caster.id and gained > 0:
                healed_other = True
            self._push_log("heal", actor=caster.name, target=ally.name, heal=gained, attack_name=ability.label,
                           text=f"Mass Cure Wounds restores {gained} Hit Points to {ally.name} ({ally.hp}/{ally.hp_max}).")
        # Life Domain L6 Blessed Healer (p. 40)
        if healed_other and is_subclass(caster, "cleric", "life_domain") and caster.class_level >= 6 and caster.hp < caster.hp_max:
            bh = min(2 + rank, caster.hp_max - caster.hp)
            if bh > 0:
                caster.hp += bh
                self._push_log("heal", actor=caster.name, target=caster.name, heal=bh, attack_name="Blessed Healer",
                               text=f"Blessed Healer restores {bh} Hit Points to {caster.name}.")
        return self.to_state()

    def _resolve_wall_of_stone(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Wall of Stone (p. 173, rules/SRD_CC_v5.2.pdf): Conc 10m opaque solid stone barrier panels (AC 15, 180 HP/panel)."""
        if aim is None:
            raise ValueError("Choose a point within 120 feet for Wall of Stone.")
        choice, _ = choose(
            caster, "wall_of_stone", "Wall of Stone",
            "Choose wall orientation (Skip cancels before spending).",
            [
                DecisionOption(id="ew", label="East-West Stone Wall (10 panels)"),
                DecisionOption(id="ns", label="North-South Stone Wall (10 panels)"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        orient = "ns" if choice == "ns" else "ew"
        rank = self._spend_l4_l6_cast(caster, ability)
        wall_tiles = wall_line_cells((aim.x, aim.y), 10, orient, self.grid)
        wall_set = set(wall_tiles)
        # Push overlapping creatures aside (p. 173).
        occ = {c for u in self.units.values() if u.hp > 0 and not u.dead for c in u.occupied_cells()} | wall_set
        for unit in list(self.units.values()):
            if unit.controller != "scenery" and unit.hp > 0 and not unit.dead and (wall_set & set(unit.occupied_cells())):
                push_cands = [
                    (unit.position.x + dx, unit.position.y + dy)
                    for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0))
                    if 0 <= unit.position.x + dx < self.grid.width and 0 <= unit.position.y + dy < self.grid.height
                    and (unit.position.x + dx, unit.position.y + dy) not in occ
                    and self.grid.is_walkable(unit.position.x + dx, unit.position.y + dy)
                ]
                if push_cands:
                    unit.position = _vec3(push_cands[0][0], push_cands[0][1])
                    occ.add(push_cands[0])
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"wall_of_stone:{caster.id}",
            ability_id="wall_of_stone",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in wall_tiles],
            meta={"opaque": True, "impassable": True, "panel_ac": 15, "panel_hp": 180, "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wall_of_stone"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} raises a solid opaque Wall of Stone ({len(wall_tiles)} tiles, AC 15, 180 HP/panel).")
        return self.to_state()

    def _resolve_cone_of_cold(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Cone of Cold (p. 117, rules/SRD_CC_v5.2.pdf): 60-ft Cone 8d8 (+1d8/slot) Cold CON half."""
        if aim is None:
            raise ValueError("Choose a direction for Cone of Cold.")
        origin = (caster.position.x, caster.position.y)
        cells = cone_cells(origin, (aim.x, aim.y), 12, self.grid)
        if not cells:
            raise ValueError("Choose a tile away from yourself to aim Cone of Cold.")
        rank = self._spend_l4_l6_cast(caster, ability)
        caster.facing = facing_toward(origin, (aim.x, aim.y))
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.id != caster.id and u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        dice_count = 8 + max(0, rank - 5)
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=dice_count, die_sides=8, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 8)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} unleashes Cone of Cold ({dice_count}d8 = {raw} Cold).")
        for target in targets:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="cold", source=caster, spell="cone_of_cold")
            note = "saves for half" if save.success else "fails CON save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Cone of Cold: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Cold damage.")
        return self.to_state()

    def _resolve_tree_stride(self: GameSession, caster: Unit, ability) -> GameState:
        """Tree Stride (p. 170, rules/SRD_CC_v5.2.pdf): Self Conc 1m teleport between living trees once/turn."""
        self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        self._add_status(caster, caster, "tree_stride", ["tree_stride"], rounds=ability.duration_rounds, concentration=True)
        caster.spell_modifiers["tree_stride"] = {"used_this_turn": False}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("buff", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} casts Tree Stride (1 min): once per turn, spend 10 ft of movement to step between living trees.")
        return self.to_state()

    def _resolve_tree_stride_step(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Tree Stride Step (p. 170): spend 10 ft movement adjacent to one tree to emerge beside another."""
        if caster.concentrating_ability != "tree_stride":
            raise ValueError("Tree Stride is not active.")
        meta = caster.spell_modifiers.get("tree_stride") or {}
        if meta.get("used_this_turn"):
            raise ValueError("You already used Tree Stride this turn.")
        if caster.movement_remaining < 2.0:
            raise ValueError("Tree Stride requires at least 10 feet (2 squares) of remaining movement.")
        trees = [u for u in self.units.values() if _is_tree_scenery(u)]
        near_entry = [t for t in trees if _min_cell_dist(caster, t) <= 1]
        if not near_entry:
            raise ValueError("You must be adjacent to a living tree to enter it.")
        if aim is None:
            raise ValueError("Choose an unoccupied tile adjacent to a destination tree.")
        dest = (aim.x, aim.y)
        occ = {c for u in self.units.values() if u.id != caster.id and u.hp > 0 and not u.dead for c in u.occupied_cells()}
        if dest in occ or not self.grid.is_walkable(dest[0], dest[1]):
            raise ValueError("Destination tile is occupied or blocked.")
        near_dest = [
            t for t in trees
            if min(chebyshev_distance(dest, c) for c in t.occupied_cells()) <= 1
        ]
        if not near_dest:
            raise ValueError("Destination must be within 5 feet of a living tree.")
        caster.movement_remaining = max(0.0, caster.movement_remaining - 2.0)
        caster.position = _vec3(dest[0], dest[1])
        caster.spell_modifiers["tree_stride"] = {"used_this_turn": True}
        self._disarm()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} steps through the trees and emerges at ({dest[0]}, {dest[1]}).")
        return self.to_state()

    def _resolve_insect_plague(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Insect Plague (p. 143, rules/SRD_CC_v5.2.pdf): 20-ft Sphere Conc 10m Difficult Terrain + Lightly Obscured + 4d10 (+1d10/slot) Piercing CON half."""
        if aim is None:
            raise ValueError("Choose a center point within 300 feet for Insect Plague.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"insect_plague:{caster.id}",
            ability_id="insect_plague",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"difficult_terrain": True, "lightly_obscured": True, "slot_level": rank, "hit_this_turn": [], "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "insect_plague"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} conjures an Insect Plague (20-ft Sphere, Difficult Terrain, Lightly Obscured).")
        self._trigger_insect_plague_area(caster, area)
        return self.to_state()

    def _trigger_insect_plague_area(self: GameSession, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> None:
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        rank = int(area.meta.get("slot_level", 5))
        dice_count = 4 + max(0, rank - 5)
        dc = unit_spell_save_dc(caster, "insect_plague")
        dice = Dice(self.rng)
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if target is None or target.hp <= 0 or target.dead or target.controller == "scenery" or target.id in hit_ids:
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            raw = dice.roll(dice_count, 10)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="piercing", source=caster, spell="insect_plague")
            note = "saves for half" if save.success else "fails CON save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Insect Plague",
                           text=f"Insect Plague: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Piercing damage.")
        area.meta["hit_this_turn"] = hit_ids

    def _resolve_summon_dragon(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Summon Dragon (p. 166, rules/SRD_CC_v5.2.pdf): Large Draconic Spirit + Shared Resistance + Rend + Breath Weapon."""
        if aim is None:
            raise ValueError("Choose an unoccupied 2x2 space within 60 feet for Summon Dragon.")
        valid = self._c5_l4_l6_valid_area_origins(caster, ability) or []
        origin = (aim.x, aim.y)
        if origin not in valid:
            raise ValueError("That 2x2 space is occupied or beyond 60 feet.")
        choice, _ = choose(
            caster, "summon_dragon", "Summon Dragon",
            "Choose Shared Resistance & Breath Weapon element (Skip cancels before spending).",
            [DecisionOption(id=el, label=el.title()) for el in DRACONIC_ELEMENTS],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        elem = choice if choice in DRACONIC_ELEMENTS else "fire"
        # Sorcerer → Draconic Sorcery → Level 18: Dragon Companion (p. 70) — optional non-Concentration 1-min mode.
        from srd.c5_tier4 import has_dragon_companion
        no_conc = False
        if has_dragon_companion(caster):
            mode_pick, _ = choose(
                caster, "dragon_companion_mode", "Dragon Companion",
                "Modify Summon Dragon so it requires no Concentration (1-minute duration)?",
                [
                    DecisionOption(id="conc", label="Standard (Concentration, 1 hour)"),
                    DecisionOption(id="no_conc", label="Dragon Companion (No Concentration, 1 minute)"),
                ],
            )
            no_conc = mode_pick == "no_conc"
        rank = self._spend_l4_l6_cast(caster, ability)
        if not no_conc:
            self._begin_concentration(caster, ability, [caster])
        dragon = make_draconic_spirit_unit(caster, origin, shared_element=elem, slot_level=rank)
        if no_conc:
            dragon.spell_modifiers["dragon_meta"] = {**(dragon.spell_modifiers.get("dragon_meta") or {}), "non_concentration": True, "rounds": 10}
        self.units[dragon.id] = dragon
        # Shared Resistances trait (p. 166): caster gains chosen element resistance until spell ends.
        if "draconic_shared_resistance" not in caster.conditions:
            caster.conditions.append("draconic_shared_resistance")
        caster.spell_modifiers["draconic_shared_resistance"] = {"element": elem, "dragon_id": dragon.id}
        if self.initiative_order and dragon.id not in self.initiative_order and caster.id in self.initiative_order:
            idx = self.initiative_order.index(caster.id) + 1
            self.initiative_order.insert(idx, dragon.id)
            self.initiative_counts[dragon.id] = self.initiative_counts.get(caster.id, 10)
            self.initiative_rolls[dragon.id] = list(self.initiative_rolls.get(caster.id, [10]))
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons a Large Draconic Spirit (AC {dragon.armor_class}, {dragon.hp_max} HP, {elem.title()} Shared Resistance & Breath).",
        )
        return self.to_state()

    def _resolve_dragon_rend(self: GameSession, dragon: Unit, ability, target: Unit) -> GameState:
        """Draconic Spirit Multiattack Rend (p. 166): floor(level/2) melee attacks, 10-ft reach, 1d6+4+level Piercing."""
        meta = dragon.spell_modifiers.get("dragon_meta") or {}
        rank = int(meta.get("slot_level", 5))
        attacks = max(2, int(meta.get("rend_attacks", rank // 2)))
        atk_bonus = int(meta.get("owner_spell_atk", dragon.attack_bonus))
        self._consume_action(dragon, magic=False)
        dice = Dice(self.rng)
        total_dealt = 0
        hits = 0
        for _ in range(attacks):
            if target.hp <= 0 or target.dead:
                break
            d20 = dice.roll(1, 20)
            if d20 == 20 or (d20 != 1 and d20 + atk_bonus >= target.armor_class):
                hits += 1
                raw = dice.roll(2 if d20 == 20 else 1, 6) + 4 + rank
                total_dealt += self._l4_l6_hurt(target, raw, dice, damage_type="piercing", source=dragon, spell="dragon_rend")
        self._disarm()
        self._push_log(
            "damage", actor=dragon.name, target=target.name, damage=total_dealt, attack_name=ability.label,
            text=f"Draconic Spirit Rends {target.name} ({hits}/{attacks} hits) for {total_dealt} Piercing damage.",
        )
        return self.to_state()

    def _resolve_dragon_breath(self: GameSession, dragon: Unit, ability, aim: Vec2 | None) -> GameState:
        """Draconic Spirit Breath Weapon (p. 166): 30-ft Cone DEX save vs owner DC, 2d6 chosen element (half on pass)."""
        if aim is None:
            raise ValueError("Choose a direction for Draconic Breath Weapon.")
        meta = dragon.spell_modifiers.get("dragon_meta") or {}
        elem = str(meta.get("element", "fire"))
        dc = int(meta.get("owner_spell_dc", 15))
        origin = (dragon.position.x, dragon.position.y)
        cells = cone_cells(origin, (aim.x, aim.y), 6, self.grid)
        cell_set = set(cells)
        self._consume_action(dragon, magic=False)
        dice = Dice(self.rng)
        raw = dice.roll(2, 6)
        targets = [
            u for u in self.units.values()
            if u.id != dragon.id and u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        self._disarm()
        for target in targets:
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=dragon, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type=elem, source=dragon, spell="dragon_breath")
            self._push_log(
                "damage", actor=dragon.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Draconic Breath ({elem.title()}): {target.name} ({save.total} vs DC {dc}) takes {dealt} {elem.title()} damage.",
            )
        return self.to_state()

    def _resolve_cloudkill(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Cloudkill (p. 116, rules/SRD_CC_v5.2.pdf): 20-ft Sphere Conc 10m Heavily Obscured, moves 10 ft away/turn, 5d8 (+1d8/slot) Poison CON half."""
        if aim is None:
            raise ValueError("Choose a center point within 120 feet for Cloudkill.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"cloudkill:{caster.id}",
            ability_id="cloudkill",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"heavily_obscured": True, "slot_level": rank, "hit_this_turn": [], "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "cloudkill"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} conjures Cloudkill (20-ft Heavily Obscured Sphere; drifts 10 ft away each turn).")
        self._trigger_cloudkill_area(caster, area, cast_turn=True)
        return self.to_state()

    def _trigger_cloudkill_area(
        self: GameSession,
        caster: Unit,
        area: AreaEffect,
        *,
        only_unit: Unit | None = None,
        cast_turn: bool = False,
    ) -> None:
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        rank = int(area.meta.get("slot_level", 5))
        dice_count = 5 + max(0, rank - 5)
        dc = unit_spell_save_dc(caster, "cloudkill")
        dice = Dice(self.rng)
        ck_ab = None
        if cast_turn and hasattr(self, "_tier4_apply_overchannel"):
            from srd.abilities import get_ability
            ck_ab = get_ability("cloudkill")
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if target is None or target.hp <= 0 or target.dead or target.controller == "scenery" or target.id in hit_ids:
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            oc_faces = (
                self._tier4_apply_overchannel(caster, ck_ab, dice, dice_count=dice_count, die_sides=8, slot_level=rank)
                if ck_ab is not None
                else None
            )
            raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 8)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="poison", source=caster, spell="cloudkill")
            note = "saves for half" if save.success else "fails CON save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Cloudkill",
                           text=f"Cloudkill: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Poison damage.")
        area.meta["hit_this_turn"] = hit_ids

    def _drift_cloudkill(self: GameSession, caster: Unit, area: AreaEffect) -> None:
        """Cloudkill p. 116: moves 10 feet (2 squares) away from caster at start of each of caster's turns."""
        dx = area.origin.x - caster.position.x
        dy = area.origin.y - caster.position.y
        step_x = (1 if dx > 0 else -1 if dx < 0 else 0) * 2
        step_y = (1 if dy > 0 else -1 if dy < 0 else 0) * 2
        if step_x == 0 and step_y == 0:
            step_y = -2
        nx = max(0, min(self.grid.width - 1, area.origin.x + step_x))
        ny = max(0, min(self.grid.height - 1, area.origin.y + step_y))
        area.origin = Vec2(x=nx, y=ny)
        area.tiles = [Vec2(x=x, y=y) for x, y in sphere_cells((nx, ny), 4, self.grid)]
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name="Cloudkill",
                       text=f"Cloudkill drifts 10 feet away from {caster.name} to ({nx}, {ny}).")
        self._trigger_cloudkill_area(caster, area)

    def _resolve_contagion(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Contagion (p. 119, rules/SRD_CC_v5.2.pdf): Touch CON save or 11d8 Necrotic + Poisoned + Disadv on chosen ability saves; 3 passes/fails."""
        choice, _ = choose(
            caster, "contagion", "Contagion",
            f"Choose an ability score for {target.name} to have Disadvantage on saves with (Skip cancels before spending).",
            [DecisionOption(id=ab, label=f"{ab} saves") for ab in CONTAGION_ABILITIES],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        chosen_ab = choice if choice in CONTAGION_ABILITIES else "CON"
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            return self.to_state()
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                            condition="poisoned", source=caster, units=self.units.values())
        if not save.success:
            raw = dice.roll(11, 8)
            dealt = self._l4_l6_hurt(target, raw, dice, damage_type="necrotic", source=caster, spell="contagion")
            if "poisoned" not in target.condition_immunities:
                self._add_status(
                    caster, target, "contagion", ["contagion", "poisoned"],
                    rounds=ability.duration_rounds, concentration=False,
                )
                target.spell_modifiers["contagion"] = {
                    "caster_id": caster.id,
                    "dc": dc,
                    "ability": chosen_ab,
                    "successes": 0,
                    "failures": 0,
                    "locked_7_days": False,
                }
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Contagion: {target.name} fails CON save ({save.total} vs DC {dc}), takes {dealt} Necrotic damage, and is Poisoned (Disadvantage on {chosen_ab} saves)!",
            )
        else:
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} resists Contagion ({save.total} vs DC {dc}).")
        return self.to_state()

    def _resolve_dominate_person(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Dominate Person (p. 126, rules/SRD_CC_v5.2.pdf): 60 ft Conc 1m (10m at L6) Humanoid WIS (Adv in combat) -> Charmed + fights for caster."""
        if (target.creature_type or "humanoid").strip().lower() != "humanoid":
            raise ValueError("Dominate Person only affects a Humanoid.")
        rank = self._spend_l4_l6_cast(caster, ability)
        duration = 100 if rank >= 6 else 10
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            return self.to_state()
        if "charmed" in target.condition_immunities:
            self._push_log("check", actor=target.name, text=f"{target.name} is immune to Charmed.")
            return self.to_state()
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(
            dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
            advantage=True, condition="charmed", source=caster, units=self.units.values(),
        )
        if not save.success:
            self._begin_concentration(caster, ability, [target])
            caster.concentration_rounds_left = duration
            orig_controller = target.controller
            target.spell_modifiers["dominate_person"] = {
                "caster_id": caster.id,
                "original_controller": orig_controller,
            }
            target.controller = caster.controller
            self._add_status(
                caster, target, "dominate_person", ["dominated", "charmed"],
                rounds=duration, concentration=True,
            )
            self._push_log(
                "save", actor=caster.name, target=target.name, attack_name=ability.label,
                text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Dominated by {caster.name}!",
            )
        else:
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} resists Dominate Person ({save.total} vs DC {dc}).")
        return self.to_state()

    def _end_dominate_person(self: GameSession, target: Unit) -> None:
        meta = target.spell_modifiers.pop("dominate_person", None)
        if isinstance(meta, dict) and meta.get("original_controller"):
            target.controller = str(meta["original_controller"])
        remove_status(target, spell="dominate_person")
        target.conditions = [c for c in target.conditions if c not in {"dominated", "charmed"}]

    def _resolve_flame_strike(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Flame Strike (p. 132, rules/SRD_CC_v5.2.pdf): 60 ft 10-ft Cyl DEX: 5d6 Fire + 5d6 Radiant (+1d6 each/slot), half on pass."""
        if aim is None:
            raise ValueError("Choose a center point within 60 feet for Flame Strike.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 2, self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        bonus_dice = max(0, rank - 5)
        raw_fire = dice.roll(5 + bonus_dice, 6)
        raw_rad = dice.roll(5 + bonus_dice, 6)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} calls down Flame Strike ({5 + bonus_dice}d6={raw_fire} Fire + {5 + bonus_dice}d6={raw_rad} Radiant).",
        )
        for target in targets:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            f_dmg = raw_fire // 2 if save.success else raw_fire
            r_dmg = raw_rad // 2 if save.success else raw_rad
            dealt = self._l4_l6_hurt(
                target, f_dmg + r_dmg, dice, source=caster, spell="flame_strike",
                components=[(f_dmg, "fire"), (r_dmg, "radiant")],
            )
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Flame Strike: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Fire+Radiant damage.")
        return self.to_state()

    def _resolve_hold_monster(self: GameSession, caster: Unit, ability, targets: list[Unit]) -> GameState:
        """Hold Monster (pp. 140–141, rules/SRD_CC_v5.2.pdf): 90 ft Conc 1m WIS -> Paralyzed any creature (+1 target/slot)."""
        rank = self._spend_l4_l6_cast(caster, ability)
        max_t = 1 + max(0, rank - 5)
        chosen = targets[:max_t]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        affected: list[Unit] = []
        for target in chosen:
            if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
                continue
            if "freedom_of_movement" in target.conditions or "paralyzed" in target.condition_immunities:
                self._push_log("check", actor=target.name, text=f"{target.name} cannot be Paralyzed.")
                continue
            save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                                condition="paralyzed", source=caster, units=self.units.values())
            if not save.success:
                affected.append(target)
                self._add_status(
                    caster, target, "hold_monster", ["hold_monster", "paralyzed", "incapacitated"],
                    rounds=ability.duration_rounds, concentration=True,
                )
                target.spell_modifiers["hold_monster"] = {"caster_id": caster.id, "dc": dc}
                self._push_log("save", actor=caster.name, target=target.name, attack_name=ability.label,
                               text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Paralyzed by Hold Monster!")
            else:
                self._push_log("check", actor=target.name, attack_name=ability.label,
                               text=f"{target.name} resists Hold Monster ({save.total} vs DC {dc}).")
        if affected:
            self._begin_concentration(caster, ability, affected)
        return self.to_state()

    def _resolve_wall_of_force(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Wall of Force (p. 172, rules/SRD_CC_v5.2.pdf): 120 ft Conc 10m invisible impassable force barrier."""
        if aim is None:
            raise ValueError("Choose a point within 120 feet for Wall of Force.")
        choice, _ = choose(
            caster, "wall_of_force", "Wall of Force",
            "Choose force barrier shape (Skip cancels before spending).",
            [
                DecisionOption(id="ew", label="East-West Force Wall (10 panels)"),
                DecisionOption(id="ns", label="North-South Force Wall (10 panels)"),
                DecisionOption(id="dome", label="10-ft Radius Force Dome"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        rank = self._spend_l4_l6_cast(caster, ability)
        if choice == "dome":
            wall_tiles = wall_ring_cells((aim.x, aim.y), 2, self.grid)
        else:
            wall_tiles = wall_line_cells((aim.x, aim.y), 10, "ns" if choice == "ns" else "ew", self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"wall_of_force:{caster.id}",
            ability_id="wall_of_force",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in wall_tiles],
            meta={
                "impassable": True,
                "invisible": True,
                "immune_to_damage": True,
                "immune_to_dispel": True,
                "force_creation": True,
                "rounds_left": ability.duration_rounds,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wall_of_force"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} erects an invisible, impervious Wall of Force ({len(wall_tiles)} tiles).")
        return self.to_state()

    def _resolve_dispel_evil_and_good(self: GameSession, caster: Unit, ability) -> GameState:
        """Dispel Evil and Good (p. 124, rules/SRD_CC_v5.2.pdf): Self Conc 1m Disadv vs Celestial/Elemental/Fey/Fiend/Undead + Break Enchantment / Dismissal."""
        self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        self._add_status(caster, caster, "dispel_evil_and_good", ["dispel_evil_and_good"],
                         rounds=ability.duration_rounds, concentration=True)
        caster.spell_modifiers["dispel_evil_and_good"] = {"types": sorted(DISPEL_EVIL_GOOD_TYPES)}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("buff", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} surrounds themselves with Dispel Evil and Good (Disadvantage on attacks from Celestials, Elementals, Fey, Fiends, and Undead).")
        return self.to_state()

    def _resolve_dispel_break_enchantment(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Dispel Evil and Good → Break Enchantment (p. 124)."""
        if caster.concentrating_ability != "dispel_evil_and_good":
            raise ValueError("Dispel Evil and Good is not active.")
        self._consume_action(caster, magic=True)
        for cond in ("charmed", "frightened", "possessed"):
            target.conditions = [c for c in target.conditions if c != cond]
        target.status_sources = [
            e for e in target.status_sources
            if not (set(e.get("conditions", [])) & {"charmed", "frightened", "possessed"})
        ]
        sync_status(target)
        self._end_concentration(caster.id)
        self._disarm()
        self._push_log("buff", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{caster.name} ends Dispel Evil and Good with Break Enchantment, freeing {target.name} from Charmed/Frightened/possession.")
        return self.to_state()

    def _resolve_dispel_dismissal(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Dispel Evil and Good → Dismissal (p. 124): CHA save or extraplanar target banished."""
        if caster.concentrating_ability != "dispel_evil_and_good":
            raise ValueError("Dispel Evil and Good is not active.")
        if (target.creature_type or "").lower() not in DISPEL_EVIL_GOOD_TYPES:
            raise ValueError("Dismissal only affects a Celestial, Elemental, Fey, Fiend, or Undead.")
        self._consume_action(caster, magic=True)
        dc = unit_spell_save_dc(caster, "dispel_evil_and_good")
        save = resolve_save(Dice(self.rng), target=target, score=target.charisma, dc=dc, ability="CHA",
                            source=caster, units=self.units.values())
        self._end_concentration(caster.id)
        self._disarm()
        if not save.success:
            target.position = _vec3(-10, -10)
            target.dead = True
            self._push_log("save", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Dismissal banishes {target.name} back to its home plane ({save.total} vs DC {dc})!")
        else:
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} resists Dismissal ({save.total} vs DC {dc}).")
        return self.to_state()

    def _resolve_animate_objects(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Animate Objects (pp. 108–109, rules/SRD_CC_v5.2.pdf): Conc 1m summons Animated Object Construct ally token(s) + Bonus Action command."""
        if aim is None:
            raise ValueError("Choose a space within 120 feet to animate objects.")
        budget = max(1, spellcasting_modifier(caster))
        choice, _ = choose(
            caster, "animate_objects", "Animate Objects",
            f"Choose Animated Object size (budget {budget}: Medium=1, Large=2, Huge=3; Skip cancels).",
            [
                DecisionOption(id="medium", label=f"Medium Constructs (up to {budget} objects, 10 HP, 1d4+3 Force)"),
                DecisionOption(id="large", label=f"Large Construct(s) (up to {max(1, budget // 2)}, 20 HP, 2d6+3+mod Force)"),
                DecisionOption(id="huge", label="Huge Construct (1 object, 40 HP, 2d12+3+mod Force)"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        size_key = choice if choice in ANIMATED_OBJECT_SIZES else "medium"
        spec = ANIMATED_OBJECT_SIZES[size_key]
        count = max(1, budget // int(spec["cost"]))
        rank = self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        occ = {c for u in self.units.values() if u.hp > 0 and not u.dead for c in u.occupied_cells()}
        fp = int(spec["footprint"])
        spawned: list[Unit] = []
        candidates = sorted(
            spawn_tiles_for_footprint(caster, self.grid, occ, getattr(self, "void_tiles", set()), footprint=fp, range_squares=24),
            key=lambda p: chebyshev_distance(p, (aim.x, aim.y)),
        )
        for idx in range(count):
            spot = next(
                (p for p in candidates if not any((p[0] + ox, p[1] + oy) in occ for ox in range(fp) for oy in range(fp))),
                None,
            )
            if spot is None:
                break
            obj = make_animated_object_unit(caster, spot, size_choice=size_key, slot_level=rank, index=idx + 1)
            self.units[obj.id] = obj
            spawned.append(obj)
            for cell in obj.occupied_cells():
                occ.add(cell)
            if self.initiative_order and obj.id not in self.initiative_order and caster.id in self.initiative_order:
                pos = self.initiative_order.index(caster.id) + 1
                self.initiative_order.insert(pos, obj.id)
                self.initiative_counts[obj.id] = self.initiative_counts.get(caster.id, 10)
                self.initiative_rolls[obj.id] = list(self.initiative_rolls.get(caster.id, [10]))
        caster.spell_modifiers["animate_objects"] = {"unit_ids": [u.id for u in spawned], "slot_level": rank}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} animates {len(spawned)} {spec['label']} Construct(s) via Animate Objects!")
        return self.to_state()

    def _resolve_command_animated_object(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Animate Objects Bonus Action mental command (p. 109)."""
        meta = caster.spell_modifiers.get("animate_objects") or {}
        ids = list(meta.get("unit_ids", []))
        active = [self.units[uid] for uid in ids if uid in self.units and self.units[uid].hp > 0 and not self.units[uid].dead]
        if not active:
            raise ValueError("You have no active Animated Objects.")
        if not caster.bonus_available:
            raise ValueError("You already used your Bonus Action this turn.")
        caster.bonus_available = False
        for obj in active:
            obj_meta = dict(obj.spell_modifiers.get("animated_meta") or {})
            obj_meta["command_target_id"] = target.id
            obj_meta["commanded"] = True
            obj.spell_modifiers["animated_meta"] = obj_meta
        self._disarm()
        self._push_log("buff", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{caster.name} mentally commands {len(active)} Animated Object(s) to attack {target.name}.")
        return self.to_state()

    def _resolve_animated_object_slam(self: GameSession, obj: Unit, ability, target: Unit) -> GameState:
        """Animated Object Slam melee Force attack (p. 109)."""
        self._consume_action(obj, magic=False)
        dice = Dice(self.rng)
        d20 = dice.roll(1, 20)
        hit = d20 == 20 or (d20 != 1 and d20 + obj.attack_bonus >= target.armor_class)
        dealt = 0
        if hit:
            dcount = obj.damage_dice * (2 if d20 == 20 else 1)
            raw = dice.roll(dcount, obj.damage_die) + obj.damage_modifier
            dealt = self._l4_l6_hurt(target, raw, dice, damage_type="force", source=obj, spell="animate_objects")
        self._disarm()
        self._push_log(
            "damage" if hit else "attack", actor=obj.name, target=target.name, damage=dealt, attack_name=ability.label,
            text=f"{obj.name} Slams {target.name} for {dealt} Force damage!" if hit else f"{obj.name}'s Slam misses {target.name}.",
        )
        return self.to_state()

    def _resolve_telekinesis(self: GameSession, caster: Unit, ability, target: Unit, *, aim: Vec2 | None = None) -> GameState:
        """Telekinesis (pp. 167–168, rules/SRD_CC_v5.2.pdf): 60 ft Conc 10m STR save -> Restrained + moved up to 30 ft."""
        if (target.size or "medium").lower() == "gargantuan":
            raise ValueError("Telekinesis can only move a Huge or smaller creature.")
        is_recast = ability.id == "telekinesis_exert"
        if is_recast:
            if caster.concentrating_ability != "telekinesis":
                raise ValueError("Telekinesis is not active.")
            self._consume_action(caster, magic=True)
            rank = int((caster.spell_modifiers.get("telekinesis") or {}).get("slot_level", 5))
        else:
            rank = self._spend_l4_l6_cast(caster, ability)
            self._begin_concentration(caster, ability, [target])
        # Release any prior gripped target if switching targets (p. 167).
        prev_id = str((caster.spell_modifiers.get("telekinesis") or {}).get("target_id", ""))
        if prev_id and prev_id != target.id and prev_id in self.units:
            prev = self.units[prev_id]
            remove_status(prev, spell="telekinesis", source=caster.id)
            prev.conditions = [c for c in prev.conditions if c not in {"telekinesis_restrained", "restrained"}]
        self._disarm()
        self.show_deployment_zone = False
        if self._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
            return self.to_state()
        dc = unit_spell_save_dc(caster, "telekinesis")
        save = resolve_save(Dice(self.rng), target=target, score=target.strength, dc=dc, ability="STR",
                            source=caster, units=self.units.values())
        if not save.success:
            if "freedom_of_movement" not in target.conditions and "restrained" not in target.condition_immunities:
                self._add_status(
                    caster, target, "telekinesis", ["telekinesis_restrained", "restrained"],
                    rounds=2, concentration=True,
                )
            # Move up to 30 ft (6 squares) toward aim (or push 1 square away if no aim given).
            moved_note = ""
            if aim is not None:
                dest = (aim.x, aim.y)
                occ = {c for u in self.units.values() if u.id != target.id and u.hp > 0 and not u.dead for c in u.occupied_cells()}
                if (
                    0 <= dest[0] < self.grid.width and 0 <= dest[1] < self.grid.height
                    and chebyshev_distance((target.position.x, target.position.y), dest) <= 6
                    and chebyshev_distance((caster.position.x, caster.position.y), dest) <= 12
                    and dest not in occ and self.grid.is_walkable(dest[0], dest[1])
                ):
                    target.position = _vec3(dest[0], dest[1])
                    moved_note = f" and moved to ({dest[0]}, {dest[1]})"
            caster.spell_modifiers["telekinesis"] = {"target_id": target.id, "slot_level": rank, "maintained": True}
            caster.concentration_target_ids = [target.id]
            self._push_log("save", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Telekinesis grips {target.name} ({save.total} vs DC {dc}): Restrained{moved_note}!")
        else:
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} resists Telekinesis ({save.total} vs DC {dc}).")
        return self.to_state()

    # ==================================================================
    # LEVEL 6 SPELLS (12)
    # ==================================================================

    def _resolve_blade_barrier(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Blade Barrier (p. 113, rules/SRD_CC_v5.2.pdf): 90 ft Conc 10m 6d10 Force DEX half + Difficult Terrain + Three-Quarters Cover."""
        if aim is None:
            raise ValueError("Choose a point within 90 feet for Blade Barrier.")
        choice, _ = choose(
            caster, "blade_barrier", "Blade Barrier",
            "Choose Blade Barrier shape (Skip cancels before spending).",
            [
                DecisionOption(id="ew", label="East-West Wall of Blades"),
                DecisionOption(id="ns", label="North-South Wall of Blades"),
                DecisionOption(id="ring", label="Ringed Wall of Blades"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        rank = self._spend_l4_l6_cast(caster, ability)
        if choice == "ring":
            wall_tiles = wall_ring_cells((aim.x, aim.y), 3, self.grid)
        else:
            wall_tiles = wall_line_cells((aim.x, aim.y), 12, "ns" if choice == "ns" else "ew", self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"blade_barrier:{caster.id}",
            ability_id="blade_barrier",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in wall_tiles],
            meta={"difficult_terrain": True, "cover": "three_quarters", "hit_this_turn": [], "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "blade_barrier"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} summons a whirling Blade Barrier (6d10 Force, Difficult Terrain, Three-Quarters Cover).")
        self._trigger_blade_barrier_area(caster, area)
        return self.to_state()

    def _trigger_blade_barrier_area(self: GameSession, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> None:
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        dc = unit_spell_save_dc(caster, "blade_barrier")
        dice = Dice(self.rng)
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if target is None or target.hp <= 0 or target.dead or target.controller == "scenery" or target.id in hit_ids:
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            raw = dice.roll(6, 10)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="force", source=caster, spell="blade_barrier")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Blade Barrier",
                           text=f"Blade Barrier slashes {target.name} ({note}, {save.total} vs DC {dc}) for {dealt} Force damage.")
        area.meta["hit_this_turn"] = hit_ids

    def _resolve_chain_lightning(self: GameSession, caster: Unit, ability, primary: Unit) -> GameState:
        """Chain Lightning (p. 114, rules/SRD_CC_v5.2.pdf): 150 ft 10d8 Lightning DEX half on primary + up to 3 (+1/slot) leaps within 30 ft."""
        rank = self._spend_l4_l6_cast(caster, ability)
        max_leaps = 3 + max(0, rank - 6)
        leaps = sorted(
            [
                u for u in self.units.values()
                if u.id != primary.id and u.id != caster.id and u.controller != caster.controller
                and u.controller != "scenery" and u.hp > 0 and not u.dead
                and _min_cell_dist(primary, u) <= 6
            ],
            key=lambda u: (_min_cell_dist(primary, u), u.id),
        )[:max_leaps]
        all_targets = [primary] + leaps
        dice = Dice(self.rng)
        raw = dice.roll(10, 8)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} unleashes Chain Lightning (10d8 = {raw} Lightning) hitting {len(all_targets)} target(s)!")
        for target in all_targets:
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="lightning", source=caster, spell="chain_lightning")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Chain Lightning: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Lightning damage.")
        return self.to_state()

    def _resolve_circle_of_death(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Circle of Death (p. 115, rules/SRD_CC_v5.2.pdf): 150 ft 60-ft Sphere CON: 8d8 (+2d8/slot) Necrotic half."""
        if aim is None:
            raise ValueError("Choose a center point within 150 feet for Circle of Death.")
        rank = self._spend_l4_l6_cast(caster, ability)
        cells = sphere_cells((aim.x, aim.y), 12, self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        dice_count = 8 + 2 * max(0, rank - 6)
        raw = dice.roll(dice_count, 8)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} unleashes Circle of Death ({dice_count}d8 = {raw} Necrotic).")
        for target in targets:
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="necrotic", source=caster, spell="circle_of_death")
            note = "saves for half" if save.success else "fails CON save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Circle of Death: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Necrotic damage.")
        return self.to_state()

    def _resolve_disintegrate(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Disintegrate (p. 124, rules/SRD_CC_v5.2.pdf): 60 ft DEX 10d6+40 (+3d6/slot) Force (0 on pass); 0 HP -> dust; auto-destroys Resilient Sphere / Wall of Force."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        # SRD p. 124 & p. 158: automatically disintegrates Resilient Sphere without harming occupant!
        if "resilient_sphere" in target.conditions:
            sphere_meta = target.spell_modifiers.get("resilient_sphere") or {}
            sp_caster = self.units.get(str(sphere_meta.get("caster_id", "")))
            if sp_caster is not None and sp_caster.concentrating_ability == "resilient_sphere":
                self._end_concentration(sp_caster.id)
            else:
                remove_status(target, spell="resilient_sphere")
                target.conditions = [c for c in target.conditions if c != "resilient_sphere"]
            self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label,
                           text=f"Disintegrate shatters the Resilient Sphere around {target.name} without harming them!")
            return self.to_state()
        # Destroy any Wall of Force overlapping target's space or adjacent if targeting a force barrier.
        destroyed_wall = False
        t_cells = set(target.occupied_cells())
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "wall_of_force" and (t_cells & {(t.x, t.y) for t in area.tiles}):
                    src.area_effects = [a for a in src.area_effects if a.id != area.id]
                    if src.concentrating_ability == "wall_of_force":
                        self._end_concentration(src.id)
                    destroyed_wall = True
        if destroyed_wall:
            self._refresh_area_projection()
            self._push_log("spell", actor=caster.name, attack_name=ability.label,
                           text=f"{caster.name}'s Disintegrate instantly destroys the Wall of Force!")
            return self.to_state()
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                            source=caster, units=self.units.values())
        if save.success:
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} dodges Disintegrate ({save.total} vs DC {dc}) and takes 0 damage.")
            return self.to_state()
        dice_count = 10 + 3 * max(0, rank - 6)
        raw = dice.roll(dice_count, 6) + 40
        dealt = self._l4_l6_hurt(target, raw, dice, damage_type="force", source=caster, spell="disintegrate")
        if target.hp <= 0:
            # Disintegrated to gray dust — only True Resurrection or Wish can revive (p. 124).
            target.dead = True
            if "disintegrated" not in target.conditions:
                target.conditions.append("disintegrated")
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Disintegrate deals {dealt} Force damage — {target.name} is reduced to 0 HP and turns to gray dust!")
        else:
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                           text=f"Disintegrate strikes {target.name} ({save.total} vs DC {dc}) for {dealt} Force damage!")
        return self.to_state()

    def _resolve_globe_of_invulnerability(self: GameSession, caster: Unit, ability) -> GameState:
        """Globe of Invulnerability (p. 136, rules/SRD_CC_v5.2.pdf): Self 10-ft immobile Emanation Conc 1m blocking L<=5 (+1/slot) spells from outside."""
        rank = self._spend_l4_l6_cast(caster, ability)
        self._begin_concentration(caster, ability, [caster])
        cells = emanation_cells(caster, 2, self.grid)
        max_blocked = 5 + max(0, rank - 6)
        area = AreaEffect(
            id=f"globe_of_invulnerability:{caster.id}",
            ability_id="globe_of_invulnerability",
            source_id=caster.id,
            slot_level=rank,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            meta={"immobile": True, "max_blocked_level": max_blocked, "rounds_left": ability.duration_rounds},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "globe_of_invulnerability"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log("buff", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} raises an immobile Globe of Invulnerability (10-ft radius, blocks L<={max_blocked} spells from outside).")
        return self.to_state()

    def _resolve_harm(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Harm (p. 139, rules/SRD_CC_v5.2.pdf): 60 ft CON 14d6 Necrotic (half on pass); fail reduces HP max (not below 1)."""
        self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                            source=caster, units=self.units.values())
        raw = dice.roll(14, 6)
        dmg = raw // 2 if save.success else raw
        # Harm cannot drop target below 1 HP in our bounded clamp? Note SRD 5.2 p. 139:
        # "This spell can't reduce a target's Hit Point maximum below 1."
        # Also clamp HP max reduction so target.hp_max stays >= 1; Aura of Life blocks HP max reduction!
        dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="necrotic", source=caster, spell="harm")
        max_note = ""
        if not save.success and dealt > 0:
            if self._aura_of_life_protects(target):
                max_note = " (Aura of Life prevents Hit Point maximum reduction!)"
            else:
                reducible = max(0, target.hp_max - 1)
                reduction = min(dealt, reducible)
                if reduction > 0:
                    target.hp_max -= reduction
                    target.hp_max_reduction += reduction
                    target.hp = min(target.hp, target.hp_max)
                    max_note = f" (Hit Point maximum reduced by {reduction} to {target.hp_max})"
        note = "saves for half" if save.success else "fails CON save"
        self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                       text=f"Harm: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Necrotic damage{max_note}.")
        return self.to_state()

    def _resolve_heal_spell(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Heal (p. 139, rules/SRD_CC_v5.2.pdf): 60 ft restores 70 (+10/slot) HP + ends Blinded, Deafened, Poisoned, Befuddlement."""
        cured_conds = [c for c in ("blinded", "deafened", "poisoned", "befuddlement", "befuddled") if c in target.conditions]
        can_heal = target.hp < target.hp_max and "healing_blocked" not in target.conditions
        if not can_heal and not cured_conds:
            raise ValueError(f"{target.name} is already at full Hit Points with no Blinded, Deafened, Poisoned, or Befuddlement conditions.")
        rank = self._spend_l4_l6_cast(caster, ability)
        base_heal = 70 + 10 * max(0, rank - 6)
        disciple = (2 + rank) if is_subclass(caster, "cleric", "life_domain") else 0
        amount = base_heal + disciple
        was_down = target.hp <= 0
        gained = min(amount, max(0, target.hp_max - max(0, target.hp))) if can_heal else 0
        if gained > 0:
            target.hp = min(target.hp_max, max(0, target.hp) + gained)
            if was_down and target.hp > 0:
                self._stand_up(target)
        for cond in cured_conds:
            target.conditions = [c for c in target.conditions if c != cond]
        target.status_sources = [
            e for e in target.status_sources
            if not (set(e.get("conditions", [])) & {"blinded", "deafened", "poisoned", "befuddlement", "befuddled"})
        ]
        target.spell_modifiers.pop("befuddlement", None)
        sync_status(target)
        # Blessed Healer (Life Cleric L6, p. 40)
        if target.id != caster.id and gained > 0 and is_subclass(caster, "cleric", "life_domain") and caster.class_level >= 6 and caster.hp < caster.hp_max:
            bh = min(2 + rank, caster.hp_max - caster.hp)
            if bh > 0:
                caster.hp += bh
        self._disarm()
        self.show_deployment_zone = False
        cond_note = f" and ends {', '.join(c.title() for c in cured_conds)}" if cured_conds else ""
        self._push_log("heal", actor=caster.name, target=target.name, heal=gained, attack_name=ability.label,
                       text=f"{caster.name} casts Heal on {target.name}: restores {gained} Hit Points ({target.hp}/{target.hp_max}){cond_note}.")
        return self.to_state()

    def _resolve_irresistible_dance(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Irresistible Dance (p. 143, rules/SRD_CC_v5.2.pdf): 30 ft Conc 1m WIS -> fail: Charmed, Speed 0, Disadv DEX/attacks, Adv vs target; pass: dances 1 turn."""
        self._spend_l4_l6_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(Dice(self.rng), target=target, score=target.wisdom, dc=dc, ability="WIS",
                            condition="charmed", source=caster, units=self.units.values())
        if save.success or "charmed" in target.condition_immunities:
            # SRD 5.2 p. 143: even on a success, dances comically until end of its next turn!
            if "irresistible_dance_brief" not in target.conditions:
                target.conditions.append("irresistible_dance_brief")
            target.movement_remaining = 0
            self._push_log("check", actor=target.name, attack_name=ability.label,
                           text=f"{target.name} succeeds on WIS save ({save.total} vs DC {dc}), but still dances in place until the end of its next turn!")
            return self.to_state()
        self._begin_concentration(caster, ability, [target])
        self._add_status(
            caster, target, "irresistible_dance", ["irresistible_dance", "charmed"],
            rounds=ability.duration_rounds, concentration=True,
        )
        target.movement_remaining = 0
        target.spell_modifiers["irresistible_dance"] = {
            "caster_id": caster.id,
            "dc": dc,
            "disadvantage_dex_and_attacks": True,
            "advantage_against": True,
        }
        self._push_log("save", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and breaks into an Irresistible Dance (Charmed, Speed 0, Disadvantage on DEX saves & attacks)!")
        return self.to_state()

    def _resolve_irresistible_dance_collect(self: GameSession, actor: Unit, ability) -> GameState:
        """Irresistible Dance (p. 143): target uses Action to repeat WIS save."""
        if "irresistible_dance" not in actor.conditions:
            raise ValueError("You are not under Irresistible Dance.")
        meta = actor.spell_modifiers.get("irresistible_dance") or {}
        dc = int(meta.get("dc", 16))
        caster = self.units.get(str(meta.get("caster_id", "")))
        self._consume_action(actor, magic=False)
        save = resolve_save(Dice(self.rng), target=actor, score=actor.wisdom, dc=dc, ability="WIS",
                            condition="charmed", source=caster, units=self.units.values())
        self._disarm()
        if save.success:
            remove_status(actor, spell="irresistible_dance")
            actor.conditions = [c for c in actor.conditions if c not in {"irresistible_dance", "charmed"}]
            actor.spell_modifiers.pop("irresistible_dance", None)
            self._push_log("buff", actor=actor.name, attack_name=ability.label,
                           text=f"{actor.name} collects themselves ({save.total} vs DC {dc}) and ends Irresistible Dance!")
        else:
            self._push_log("check", actor=actor.name, attack_name=ability.label,
                           text=f"{actor.name} fails to stop dancing ({save.total} vs DC {dc}).")
        return self.to_state()

    def _resolve_sunbeam(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Sunbeam (pp. 166–167, rules/SRD_CC_v5.2.pdf): Self Conc 1m 60x5 ft Line 6d8 Radiant + Blinded CON half, repeatable via sunbeam_bolt."""
        if aim is None:
            raise ValueError("Choose a direction for Sunbeam.")
        origin = (caster.position.x, caster.position.y)
        cells = line_cells(origin, (aim.x, aim.y), 12, self.grid)
        if not cells:
            raise ValueError("Choose a tile away from yourself to fire Sunbeam.")
        is_recast = ability.id == "sunbeam_bolt"
        if is_recast:
            if caster.concentrating_ability != "sunbeam":
                raise ValueError("Sunbeam is not active.")
            self._consume_action(caster, magic=True)
        else:
            self._spend_l4_l6_cast(caster, ability)
            self._begin_concentration(caster, ability, [caster])
            if "sunbeam" not in caster.conditions:
                caster.conditions.append("sunbeam")
            caster.spell_modifiers["sunbeam"] = {"sunlight_radius_feet": 30}
        caster.facing = facing_toward(origin, (aim.x, aim.y))
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.id != caster.id and u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        raw = dice.roll(6, 8) + self._l6_12_spell_damage_bonus(caster, ability.id, "radiant")
        dc = unit_spell_save_dc(caster, "sunbeam")
        from srd.c5_l6_12_classes import (
            clear_sculpted_targets,
            is_sculpted_target,
            sculpt_spells_eligible_targets,
            sculpt_spells_max_targets,
        )
        auto_sculpted = False
        sculpt_cap = sculpt_spells_max_targets(caster, ability.id, 6)
        if sculpt_cap > 0 and not any(is_sculpted_target(caster, t) for t in targets):
            allies = [
                u.id
                for u in sculpt_spells_eligible_targets(caster, targets, self.units.values())
                if u.controller == caster.controller
            ][:sculpt_cap]
            if allies:
                self._l6_12_sculpt_evocation(caster, ability.id, 6, allies, targets)
                auto_sculpted = True
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} fires a brilliant Sunbeam ({raw} Radiant, sunlight)!")
        try:
            for target in targets:
                sculpted = is_sculpted_target(caster, target)
                save = self._l6_12_resolve_save(
                    target, score=target.constitution, dc=dc, ability="CON", source=caster, dice=dice
                )
                dmg = self._l6_12_save_damage(
                    target, raw, save_ability="CON", save_succeeded=save.success, half_on_save=True, caster=caster
                )
                dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="radiant", source=caster, spell="sunbeam") if dmg > 0 else 0
                blind_note = ""
                if not sculpted and not save.success and target.hp > 0 and not target.dead and "blinded" not in target.condition_immunities:
                    self._add_status(caster, target, "sunbeam", ["blinded", "sunbeam_blind"], rounds=1, concentration=False)
                    target.spell_modifiers["sunbeam_blind"] = {"caster_id": caster.id}
                    blind_note = " and is Blinded"
                note = "protected by Sculpt Spells" if sculpted else ("saves for half" if save.success else "fails CON save")
                self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                               text=f"Sunbeam: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Radiant damage{blind_note}!")
        finally:
            if auto_sculpted:
                clear_sculpted_targets(caster)
        return self.to_state()

    def _resolve_true_seeing(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """True Seeing (p. 171, rules/SRD_CC_v5.2.pdf): Touch 1h no Conc -> 120-ft Truesight."""
        self._spend_l4_l6_cast(caster, ability)
        self._add_status(caster, target, "true_seeing", ["true_seeing"], rounds=ability.duration_rounds, concentration=False)
        target.timed_conditions["true_seeing"] = ability.duration_rounds
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("buff", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{caster.name} grants {target.name} True Seeing (120-ft Truesight, 1 hour).")
        return self.to_state()

    def _resolve_freezing_sphere(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Freezing Sphere (p. 134, rules/SRD_CC_v5.2.pdf): 300 ft 60-ft Sphere CON 10d6 (+1d6/slot) Cold half + freezes water (Restrained)."""
        if aim is None:
            raise ValueError("Choose a center point for Freezing Sphere.")
        if ability.id == "freezing_sphere_hurl":
            held = caster.spell_modifiers.pop(GLOBE, None)
            if not isinstance(held, dict):
                raise ValueError("You are not holding a Freezing Sphere globe.")
            rank = int(held.get("slot_level", 6))
            self._consume_action(caster, magic=False)
        else:
            choice = "fire"  # Computer-controlled casters never hold the globe.
            if caster.controller == "player":
                choice, _ = choose(
                    caster, "freezing_sphere", "Freezing Sphere",
                    "Fire the globe now, or keep it to throw within 1 minute? Skip cancels before spending.",
                    [
                        DecisionOption(id="fire", label="Fire it at the chosen point"),
                        DecisionOption(id="hold", label="Keep the globe in hand"),
                    ],
                )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            rank = self._spend_l4_l6_cast(caster, ability)
            if choice == "hold":
                caster.spell_modifiers[GLOBE] = {"slot_level": rank, "rounds_left": GLOBE_ROUNDS}
                self._disarm()
                self.show_deployment_zone = False
                self._push_log("spell", actor=caster.name, attack_name=ability.label,
                               text=f"{caster.name} keeps the Freezing Sphere globe in hand. It explodes in 1 minute unless thrown.")
                return self.to_state()
        return self._detonate_freezing_sphere(caster, ability.label, aim, rank)

    def _detonate_freezing_sphere(self: GameSession, caster: Unit, label: str, aim: Vec2, rank: int) -> GameState:
        """The globe shatters at `aim`, thrown or not, "with the same effect" (p. 134)."""
        cells = sphere_cells((aim.x, aim.y), 12, self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        dice_count = 10 + max(0, rank - 6)
        raw = dice.roll(dice_count, 6)
        dc = unit_spell_save_dc(caster, "freezing_sphere")
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=label,
                       text=f"{caster.name} detonates Freezing Sphere ({dice_count}d6 = {raw} Cold).")
        for target in targets:
            save = resolve_save(dice, target=target, score=target.constitution, dc=dc, ability="CON",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="cold", source=caster, spell="freezing_sphere")
            ice_note = ""
            if target.submerged and target.hp > 0 and not target.dead and "freedom_of_movement" not in target.conditions:
                self._add_status(caster, target, "freezing_sphere", ["restrained"], rounds=10, concentration=False)
                ice_note = " and is trapped in frozen water (Restrained)"
            note = "saves for half" if save.success else "fails CON save"
            self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=label,
                           text=f"Freezing Sphere: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Cold damage{ice_note}.")
        return self.to_state()

    def _resolve_eyebite(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        """Eyebite (p. 129, rules/SRD_CC_v5.2.pdf): 60 ft Conc 1m WIS save -> Asleep, Panicked, or Sickened."""
        is_gaze = ability.id == "eyebite_gaze"
        if is_gaze:
            if caster.concentrating_ability != "eyebite":
                raise ValueError("Eyebite is not active.")
            eb_meta = dict(caster.spell_modifiers.get("eyebite") or {})
            if target.id in eb_meta.get("immune_ids", []):
                raise ValueError(f"{target.name} already succeeded against your Eyebite and cannot be targeted again.")
        choice, _ = choose(
            caster, "eyebite", "Eyebite",
            f"Choose Eyebite affliction for {target.name} (Skip cancels before spending).",
            [DecisionOption(id=k, label=lbl) for k, lbl in EYEBITE_MODES],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        if choice not in {"asleep", "panicked", "sickened"}:
            choice = "asleep"
        if is_gaze:
            self._consume_action(caster, magic=True)
            eb_meta = dict(caster.spell_modifiers.get("eyebite") or {"immune_ids": [], "affected_ids": []})
        else:
            rank = self._spend_l4_l6_cast(caster, ability)
            self._begin_concentration(caster, ability, [target])
            eb_meta = {"slot_level": rank, "immune_ids": [], "affected_ids": []}
        self._disarm()
        self.show_deployment_zone = False
        dc = unit_spell_save_dc(caster, "eyebite")
        dice = Dice(self.rng)
        save_cond = {"asleep": "unconscious", "panicked": "frightened", "sickened": "poisoned"}[choice]
        save = resolve_save(
            dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
            condition=save_cond, source=caster, units=self.units.values(),
        )
        immune_ids = list(eb_meta.get("immune_ids", []))
        affected_ids = list(eb_meta.get("affected_ids", []))
        if save.success:
            if target.id not in immune_ids:
                immune_ids.append(target.id)
            eb_meta["immune_ids"] = immune_ids
            caster.spell_modifiers["eyebite"] = eb_meta
            self._push_log(
                "save", actor=target.name, attack_name=ability.label,
                save_ability="WIS", save_dc=dc, save_success=True,
                text=f"{target.name} resists Eyebite ({save.total} vs DC {dc}) and cannot be targeted by this cast again.",
            )
            return self.to_state()
        if target.id not in affected_ids:
            affected_ids.append(target.id)
        eb_meta["affected_ids"] = affected_ids
        caster.spell_modifiers["eyebite"] = eb_meta
        if target.id not in caster.concentration_target_ids:
            caster.concentration_target_ids.append(target.id)
        if save_cond in target.condition_immunities:
            self._push_log(
                "save", actor=target.name, attack_name=ability.label,
                save_ability="WIS", save_dc=dc, save_success=False,
                text=f"{target.name} fails WIS save vs Eyebite ({save.total} vs DC {dc}) but is immune to {save_cond.title()}.",
            )
            return self.to_state()
        if choice == "asleep":
            from srd.c5_species import species_immune_magical_sleep
            if species_immune_magical_sleep(target):
                self._push_log(
                    "spell", actor=caster.name, target=target.name,
                    text=f"{target.name} cannot be put to sleep by magic (Eyebite: Asleep has no effect).",
                )
                return self.to_state()
            self._add_status(
                caster, target, "eyebite", ["eyebite_asleep", "unconscious", "incapacitated"],
                rounds=ability.duration_rounds or 10, concentration=True,
            )
            effect_desc = "falls Asleep (Unconscious; wakes on damage)"
        elif choice == "panicked":
            self._add_status(
                caster, target, "eyebite", ["eyebite_panicked", "frightened"],
                rounds=ability.duration_rounds or 10, concentration=True,
            )
            target.frightened_of = caster.id
            effect_desc = "becomes Panicked (Frightened; must flee)"
        else:
            self._add_status(
                caster, target, "eyebite", ["eyebite_sickened", "poisoned"],
                rounds=ability.duration_rounds or 10, concentration=True,
            )
            effect_desc = "becomes Sickened (Poisoned)"
        target.spell_modifiers["eyebite_affliction"] = {"mode": choice, "caster_id": caster.id}
        self._push_log(
            "save", actor=caster.name, target=target.name, attack_name=ability.label,
            save_ability="WIS", save_dc=dc, save_success=False,
            text=f"Eyebite ({choice.title()}): {target.name} fails WIS save ({save.total} vs DC {dc}) and {effect_desc}!",
        )
        return self.to_state()

    def _resolve_wall_of_thorns(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        """Wall of Thorns (p. 173, rules/SRD_CC_v5.2.pdf): 120 ft Conc 10m opaque brush; 4x move cost; 7d8 (+1d8/slot) Piercing on appear, Slashing on entry/turn end."""
        if aim is None:
            raise ValueError("Choose a point within 120 feet for Wall of Thorns.")
        choice, _ = choose(
            caster, "wall_of_thorns", "Wall of Thorns",
            "Choose Wall of Thorns shape (Skip cancels before spending).",
            [
                DecisionOption(id="ew", label="60-ft East-West Wall of Thorns"),
                DecisionOption(id="ns", label="60-ft North-South Wall of Thorns"),
                DecisionOption(id="ring", label="20-ft Ring of Thorns"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        rank = self._spend_l4_l6_cast(caster, ability)
        if choice == "ring":
            wall_tiles = wall_ring_cells((aim.x, aim.y), 2, self.grid)
        else:
            wall_tiles = wall_line_cells((aim.x, aim.y), 12, "ns" if choice == "ns" else "ew", self.grid)
        self._begin_concentration(caster, ability, [caster])
        area = AreaEffect(
            id=f"wall_of_thorns:{caster.id}",
            ability_id="wall_of_thorns",
            source_id=caster.id,
            slot_level=rank,
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in wall_tiles],
            meta={
                "opaque": True,
                "difficult_terrain": True,
                "thorns_cost_4x": True,
                "slot_level": rank,
                "hit_this_turn": [],
                "rounds_left": ability.duration_rounds,
            },
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "wall_of_thorns"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        dice = Dice(self.rng)
        dice_count = 7 + max(0, rank - 6)
        dc = unit_spell_save_dc(caster, ability.id)
        wall_set = set(wall_tiles)
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} raises an opaque Wall of Thorns ({len(wall_tiles)} tiles, 4x move cost, {dice_count}d8 Piercing/Slashing).",
        )
        for target in list(self.units.values()):
            if target.hp <= 0 or target.dead or target.controller == "scenery":
                continue
            if not (wall_set & set(target.occupied_cells())):
                continue
            save = resolve_save(
                dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                source=caster, units=self.units.values(),
            )
            raw = dice.roll(dice_count, 8)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="piercing", source=caster, spell="wall_of_thorns")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"Wall of Thorns impales {target.name} ({note}, {save.total} vs DC {dc}) for {dealt} Piercing damage!",
            )
        return self.to_state()

    def _trigger_wall_of_thorns_area(self: GameSession, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> None:
        """Wall of Thorns (p. 173): first time entering on a turn or ending turn in wall -> DEX save vs 7d8 (+1d8/slot) Slashing."""
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        rank = int(area.meta.get("slot_level", 6))
        dice_count = 7 + max(0, rank - 6)
        dc = unit_spell_save_dc(caster, "wall_of_thorns")
        dice = Dice(self.rng)
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if target is None or target.hp <= 0 or target.dead or target.controller == "scenery" or target.id in hit_ids:
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(
                dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                source=caster, units=self.units.values(),
            )
            raw = dice.roll(dice_count, 8)
            dmg = raw // 2 if save.success else raw
            dealt = self._l4_l6_hurt(target, dmg, dice, damage_type="slashing", source=caster, spell="wall_of_thorns")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Wall of Thorns",
                text=f"Wall of Thorns slashes {target.name} ({note}, {save.total} vs DC {dc}) for {dealt} Slashing damage.",
            )
        area.meta["hit_this_turn"] = hit_ids

    def _c5_l4_l6_thorns_extra_cost(
        self: GameSession, unit: Unit, a: tuple[int, int], b: tuple[int, int]
    ) -> float:
        """Wall of Thorns p. 173: 4 ft per 1 ft (+2x on top of Difficult Terrain 2x = 4x total)."""
        if (
            "freedom_of_movement" in unit.conditions
            or "flying" in unit.conditions
            or unit.movement_mode == "flight"
            or "gaseous_form" in unit.conditions
            or "wind_walk" in unit.conditions
        ):
            return 0.0
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "wall_of_thorns" and b in {(t.x, t.y) for t in area.tiles}:
                    return 2.0 * step_cost(a, b)
        return 0.0

    # ==================================================================
    # Lifecycle hooks: Concentration end, Turn Start, Turn End, Movement
    # ==================================================================

    def _c5_l4_l6_on_end_concentration(self: GameSession, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False) -> None:
        """Clean up L4–L6 Concentration effects when `caster_id` drops Concentration on `ability_id`."""
        caster = self.units.get(caster_id)
        if caster is None:
            return
        if ability_id == "banishment":
            self._restore_banished_units(caster, full_duration_elapsed=full_duration_elapsed)
        elif ability_id == "polymorph":
            for tid in list(caster.concentration_target_ids):
                t = self.units.get(tid)
                if t is not None and "polymorphed" in t.conditions:
                    self._revert_polymorph(t)
        elif ability_id == "dominate_person":
            for tid in list(caster.concentration_target_ids):
                t = self.units.get(tid)
                if t is not None and "dominated" in t.conditions:
                    self._end_dominate_person(t)
        elif ability_id == "summon_dragon":
            meta = caster.spell_modifiers.pop("draconic_shared_resistance", None)
            caster.conditions = [c for c in caster.conditions if c != "draconic_shared_resistance"]
            if isinstance(meta, dict) and meta.get("dragon_id"):
                self._remove_l4_l6_summon(str(meta["dragon_id"]))
        elif ability_id == "animate_objects":
            meta = caster.spell_modifiers.pop("animate_objects", None)
            if isinstance(meta, dict):
                for uid in list(meta.get("unit_ids", [])):
                    self._remove_l4_l6_summon(str(uid))
        elif ability_id == "wall_of_stone" and full_duration_elapsed:
            # SRD p. 173: if Concentration lasts the full 10 minutes, Wall of Stone becomes permanent!
            for area in caster.area_effects:
                if area.ability_id == "wall_of_stone":
                    area.meta["non_concentration"] = True
                    area.meta["permanent"] = True
        elif ability_id == "arcane_eye":
            caster.spell_modifiers.pop("arcane_eye", None)
            caster.conditions = [c for c in caster.conditions if c != "arcane_eye"]
        elif ability_id == "aura_of_life":
            caster.conditions = [c for c in caster.conditions if c != "aura_of_life"]
        elif ability_id == "tree_stride":
            caster.spell_modifiers.pop("tree_stride", None)
            caster.conditions = [c for c in caster.conditions if c != "tree_stride"]
        elif ability_id == "sunbeam":
            caster.spell_modifiers.pop("sunbeam", None)
            caster.conditions = [c for c in caster.conditions if c != "sunbeam"]
        elif ability_id == "eyebite":
            caster.spell_modifiers.pop("eyebite", None)
            for u in list(self.units.values()):
                if set(u.conditions) & {"eyebite_asleep", "eyebite_panicked", "eyebite_sickened"}:
                    aff = u.spell_modifiers.get("eyebite_affliction") or {}
                    if aff.get("caster_id") in {None, "", caster_id}:
                        remove_status(u, spell="eyebite", source=caster_id)
                        u.conditions = [
                            c for c in u.conditions
                            if c not in {"eyebite_asleep", "eyebite_panicked", "eyebite_sickened", "unconscious", "incapacitated", "frightened", "poisoned"}
                        ]
                        if u.frightened_of == caster_id:
                            u.frightened_of = None
                        u.spell_modifiers.pop("eyebite_affliction", None)
        elif ability_id == "dispel_evil_and_good":
            caster.spell_modifiers.pop("dispel_evil_and_good", None)
            caster.conditions = [c for c in caster.conditions if c != "dispel_evil_and_good"]
        elif ability_id == "telekinesis":
            meta = caster.spell_modifiers.pop("telekinesis", None)
            if isinstance(meta, dict) and meta.get("target_id") in self.units:
                t = self.units[str(meta["target_id"])]
                remove_status(t, spell="telekinesis", source=caster_id)
                t.conditions = [c for c in t.conditions if c not in {"telekinesis_restrained", "restrained"}]
        for u in list(self.units.values()):
            if ability_id == "greater_invisibility" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c not in {"greater_invisibility", "invisible"}]
            elif ability_id == "stoneskin" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c != "stoneskin"]
                u.spell_modifiers.pop("stoneskin", None)
            elif ability_id == "resilient_sphere" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c != "resilient_sphere"]
                u.spell_modifiers.pop("resilient_sphere", None)
            elif ability_id == "phantasmal_killer" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c != "phantasmal_killer"]
                u.spell_modifiers.pop("phantasmal_killer", None)
            elif ability_id == "confusion" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c != "confused"]
                u.spell_modifiers.pop("confusion", None)
            elif ability_id == "hold_monster" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c not in {"hold_monster", "paralyzed", "incapacitated"}]
                u.spell_modifiers.pop("hold_monster", None)
            elif ability_id == "irresistible_dance" and u.id in caster.concentration_target_ids:
                u.conditions = [c for c in u.conditions if c not in {"irresistible_dance", "charmed"}]
                u.spell_modifiers.pop("irresistible_dance", None)
            elif ability_id == "black_tentacles":
                remove_status(u, spell="black_tentacles", source=caster_id)
                u.conditions = [c for c in u.conditions if c not in {"black_tentacles", "restrained"}]
                u.spell_modifiers.pop("black_tentacles", None)
        from game_spells_l4_l6 import run_end_concentration
        run_end_concentration(self, caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)
        from game_spells_l7_l9 import run_end_concentration as _run_l7_l9_end_conc
        _run_l7_l9_end_conc(self, caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)

    def _remove_l4_l6_summon(self: GameSession, uid: str) -> None:
        self.units.pop(uid, None)
        if uid in self.initiative_order:
            active_id = self.active_unit_id
            self.initiative_order = [x for x in self.initiative_order if x != uid]
            self.initiative_counts.pop(uid, None)
            if active_id and active_id in self.initiative_order:
                self.initiative_index = self.initiative_order.index(active_id)
            elif self.initiative_order:
                self.initiative_index = min(self.initiative_index, len(self.initiative_order) - 1)

    def _c5_l4_l6_turn_start(self: GameSession, unit: Unit) -> None:
        """Start-of-turn L4–L6 triggers (Aura of Life 1-HP recovery, Cloudkill drift, Confusion d10, Guardian of Faith, Sunbeam Blind end, Irresistible Dance, Tree Stride reset)."""
        # Reset per-turn area ledgers on every turn start.
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id in {"black_tentacles", "wall_of_fire", "wall_of_thorns", "insect_plague", "cloudkill", "blade_barrier", "guardian_of_faith"}:
                    area.meta["hit_this_turn"] = []
        # A held Freezing Sphere globe explodes after 1 minute (p. 134), whoever is still holding it.
        globe = unit.spell_modifiers.get(GLOBE)
        if age_held_globe(unit, 1):
            self._detonate_freezing_sphere(
                unit, "Freezing Sphere", Vec2(x=unit.position.x, y=unit.position.y), int(globe["slot_level"]))
        if unit.dead or unit.controller == "scenery":
            return
        # Aura of Life (p. 111): 0-HP ally starting turn in aura regains 1 HP!
        if unit.hp == 0 and self._aura_of_life_protects(unit):
            unit.hp = 1
            self._stand_up(unit)
            self._push_log("heal", actor=unit.name, heal=1, attack_name="Aura of Life",
                           text=f"Aura of Life restores 1 Hit Point to {unit.name} at the start of their turn!")
        # Regenerate (p. 158): 0-HP living target regains 1 HP at start of its turn.
        if unit.hp == 0 and "regenerate" in unit.conditions and "healing_blocked" not in unit.conditions:
            unit.hp = 1
            self._stand_up(unit)
            unit.spell_modifiers["_regenerated_this_turn"] = True
            self._push_log(
                "heal", actor=unit.name, target=unit.name, heal=1, attack_name="Regenerate",
                text=f"Regenerate knits {unit.name}'s wounds, restoring 1 Hit Point ({unit.hp}/{unit.hp_max} HP).",
            )
        if unit.hp <= 0:
            return
        # Sunbeam Blinded expires at start of caster's next turn (p. 166).
        for other in self.units.values():
            if "sunbeam_blind" in other.conditions:
                meta = other.spell_modifiers.get("sunbeam_blind") or {}
                if meta.get("caster_id") == unit.id:
                    remove_status(other, spell="sunbeam")
                    other.conditions = [c for c in other.conditions if c not in {"sunbeam_blind", "blinded"}]
                    other.spell_modifiers.pop("sunbeam_blind", None)
        # Cloudkill drifts 10 ft away from caster at start of caster's turn (p. 116).
        for area in list(unit.area_effects):
            if area.ability_id == "cloudkill":
                self._drift_cloudkill(unit, area)
        # Tree Stride once-per-turn reset (p. 170).
        if "tree_stride" in unit.conditions:
            unit.spell_modifiers["tree_stride"] = {"used_this_turn": False}
        # Confusion d10 behavior (p. 117).
        if "confused" in unit.conditions:
            self._apply_confusion_turn_start(unit)
        # Irresistible Dance: spends all movement dancing in place (p. 143).
        if "irresistible_dance" in unit.conditions or "irresistible_dance_brief" in unit.conditions:
            unit.movement_remaining = 0
        # Resilient Sphere: half Speed while rolling (p. 158).
        if "resilient_sphere" in unit.conditions:
            unit.movement_remaining = unit.movement_remaining / 2.0
        # Guardian of Faith: enemy starting turn within 10 ft (p. 137).
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "guardian_of_faith":
                    self._trigger_guardian_of_faith(src, area, unit)
        from game_spells_l4_l6 import run_turn_start
        run_turn_start(self, unit)
        from game_spells_l7_l9 import run_turn_start as _run_l7_l9_turn_start
        _run_l7_l9_turn_start(self, unit)

    def _c5_l4_l6_turn_end(self: GameSession, unit: Unit) -> None:
        """End-of-turn L4–L6 triggers (Vitriolic Sphere burn, Phantasmal Killer, Contagion 3-save tracker, Confusion/Hold Monster retries, area hazards)."""
        if unit.dead or unit.controller == "scenery":
            return
        dice = Dice(self.rng)
        # Vitriolic Sphere delayed 5d4 Acid burn (p. 172).
        if "vitriolic_sphere_burn" in unit.conditions and unit.hp > 0:
            meta = unit.spell_modifiers.pop("vitriolic_sphere_burn", {})
            unit.conditions = [c for c in unit.conditions if c != "vitriolic_sphere_burn"]
            caster = self.units.get(str(meta.get("caster_id", "")))
            raw = dice.roll(5, 4)
            dealt = self._l4_l6_hurt(unit, raw, dice, damage_type="acid", source=caster, spell="vitriolic_sphere")
            self._push_log("damage", actor=caster.name if caster else "Acid", target=unit.name, damage=dealt,
                           attack_name="Vitriolic Sphere",
                           text=f"Lingering Vitriolic Sphere acid burns {unit.name} for {dealt} Acid damage!")
        # Phantasmal Killer end-of-turn WIS save or 4d10 (+1d10/slot) Psychic (p. 152).
        if "phantasmal_killer" in unit.conditions and unit.hp > 0:
            meta = unit.spell_modifiers.get("phantasmal_killer") or {}
            caster = self.units.get(str(meta.get("caster_id", "")))
            if caster is not None and not caster.dead:
                dc = unit_spell_save_dc(caster, "phantasmal_killer")
                save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                    source=caster, units=self.units.values())
                if save.success:
                    remove_status(unit, spell="phantasmal_killer")
                    unit.conditions = [c for c in unit.conditions if c != "phantasmal_killer"]
                    unit.spell_modifiers.pop("phantasmal_killer", None)
                    self._push_log("buff", actor=unit.name, attack_name="Phantasmal Killer",
                                   text=f"{unit.name} overcomes Phantasmal Killer ({save.total} vs DC {dc})!")
                else:
                    rank = int(meta.get("slot_level", 4))
                    raw = dice.roll(4 + max(0, rank - 4), 10)
                    dealt = self._l4_l6_hurt(unit, raw, dice, damage_type="psychic", source=caster, spell="phantasmal_killer")
                    self._push_log("damage", actor=caster.name, target=unit.name, damage=dealt, attack_name="Phantasmal Killer",
                                   text=f"Phantasmal Killer torments {unit.name} ({save.total} vs DC {dc}) for {dealt} Psychic damage!")
        # Persistent area end-of-turn hazards (Black Tentacles, Wall of Fire, Insect Plague, Cloudkill, Blade Barrier).
        if unit.hp > 0:
            for src in list(self.units.values()):
                for area in list(src.area_effects):
                    if area.ability_id == "black_tentacles":
                        self._trigger_black_tentacles_area(src, area, only_unit=unit)
                    elif area.ability_id == "wall_of_fire":
                        self._trigger_wall_of_fire_burn(src, area, unit, hot_side_counts=True)
                    elif area.ability_id == "insect_plague":
                        self._trigger_insect_plague_area(src, area, only_unit=unit)
                    elif area.ability_id == "cloudkill":
                        self._trigger_cloudkill_area(src, area, only_unit=unit)
                    elif area.ability_id == "blade_barrier":
                        self._trigger_blade_barrier_area(src, area, only_unit=unit)
                    elif area.ability_id == "wall_of_thorns":
                        self._trigger_wall_of_thorns_area(src, area, only_unit=unit)
        # Eyebite Panicked (p. 129): ends if target ends turn >60 ft away or without LOS to caster.
        if "eyebite_panicked" in unit.conditions and unit.hp > 0:
            aff = unit.spell_modifiers.get("eyebite_affliction") or {}
            eb_caster = self.units.get(str(aff.get("caster_id", "")))
            out_of_range = eb_caster is None or eb_caster.dead or _min_cell_dist(unit, eb_caster) > 12
            no_sight = (
                not out_of_range
                and eb_caster is not None
                and not has_los(
                    (unit.position.x, unit.position.y),
                    (eb_caster.position.x, eb_caster.position.y),
                    occluder_cells(self.units.values(), unit.id, eb_caster.id),
                )
            )
            if out_of_range or no_sight:
                remove_status(unit, spell="eyebite")
                unit.conditions = [c for c in unit.conditions if c not in {"eyebite_panicked", "frightened"}]
                if eb_caster is not None and unit.frightened_of == eb_caster.id:
                    unit.frightened_of = None
                unit.spell_modifiers.pop("eyebite_affliction", None)
                self._push_log("buff", actor=unit.name, attack_name="Eyebite",
                               text=f"{unit.name} escapes Eyebite's sight/range and shakes off Panicked!")
        # Confusion end-of-turn WIS retry (p. 117).
        if "confused" in unit.conditions and unit.hp > 0:
            meta = unit.spell_modifiers.get("confusion") or {}
            dc = int(meta.get("dc", 15))
            caster = self.units.get(str(meta.get("caster_id", "")))
            save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                source=caster, units=self.units.values())
            if save.success:
                remove_status(unit, spell="confusion")
                unit.conditions = [c for c in unit.conditions if c != "confused"]
                unit.spell_modifiers.pop("confusion", None)
                self._push_log("buff", actor=unit.name, attack_name="Confusion",
                               text=f"{unit.name} shakes off Confusion ({save.total} vs DC {dc})!")
        # Hold Monster end-of-turn WIS retry (p. 141).
        if "hold_monster" in unit.conditions and unit.hp > 0:
            meta = unit.spell_modifiers.get("hold_monster") or {}
            dc = int(meta.get("dc", 15))
            caster = self.units.get(str(meta.get("caster_id", "")))
            save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                condition="paralyzed", source=caster, units=self.units.values())
            if save.success:
                remove_status(unit, spell="hold_monster")
                unit.conditions = [c for c in unit.conditions if c not in {"hold_monster", "paralyzed", "incapacitated"}]
                unit.spell_modifiers.pop("hold_monster", None)
                self._push_log("buff", actor=unit.name, attack_name="Hold Monster",
                               text=f"{unit.name} breaks free of Hold Monster ({save.total} vs DC {dc})!")
        # Contagion 3-success / 3-failure CON tracker (p. 119).
        if "contagion" in unit.conditions and unit.hp > 0:
            meta = dict(unit.spell_modifiers.get("contagion") or {})
            if not meta.get("locked_7_days"):
                dc = int(meta.get("dc", 15))
                caster = self.units.get(str(meta.get("caster_id", "")))
                save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON",
                                    condition="poisoned", source=caster, units=self.units.values())
                if save.success:
                    meta["successes"] = int(meta.get("successes", 0)) + 1
                    if meta["successes"] >= 3:
                        remove_status(unit, spell="contagion")
                        unit.conditions = [c for c in unit.conditions if c not in {"contagion", "poisoned"}]
                        unit.spell_modifiers.pop("contagion", None)
                        self._push_log("buff", actor=unit.name, attack_name="Contagion",
                                       text=f"{unit.name} reaches 3 CON successes and overcomes Contagion!")
                    else:
                        unit.spell_modifiers["contagion"] = meta
                else:
                    meta["failures"] = int(meta.get("failures", 0)) + 1
                    if meta["failures"] >= 3:
                        meta["locked_7_days"] = True
                        self._push_log("save", actor=unit.name, attack_name="Contagion",
                                       text=f"{unit.name} fails 3 CON saves — Contagion takes hold for 7 days!")
                    unit.spell_modifiers["contagion"] = meta
        # Brief 1-turn Irresistible Dance expires at end of target's turn (p. 143).
        if "irresistible_dance_brief" in unit.conditions:
            unit.conditions = [c for c in unit.conditions if c != "irresistible_dance_brief"]
        # Ice Storm Difficult Terrain expires at end of caster's next turn (p. 141).
        for area in list(unit.area_effects):
            if area.ability_id == "ice_storm":
                rem = int(area.meta.get("rounds_left", 1)) - 1
                area.meta["rounds_left"] = rem
                if rem <= 0:
                    unit.area_effects = [a for a in unit.area_effects if a.id != area.id]
                    self._refresh_area_projection()
        from game_spells_l4_l6 import run_turn_end
        run_turn_end(self, unit)
        from game_spells_l7_l9 import run_turn_end as _run_l7_l9_turn_end
        _run_l7_l9_turn_end(self, unit)

    def _c5_l4_l6_on_unit_moved(self: GameSession, unit: Unit) -> None:
        """Movement hook: keep Aura of Life centered on caster and trigger area entries."""
        # Recenter Aura of Life Emanation if caster moved (Globe of Invulnerability is immobile!).
        for area in unit.area_effects:
            if area.ability_id == "aura_of_life":
                cells = emanation_cells(unit, 6, self.grid)
                area.origin = Vec2(x=unit.position.x, y=unit.position.y)
                area.tiles = [Vec2(x=x, y=y) for x, y in cells]
                self._refresh_area_projection()
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            return
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "black_tentacles":
                    self._trigger_black_tentacles_area(src, area, only_unit=unit)
                elif area.ability_id == "wall_of_fire":
                    self._trigger_wall_of_fire_burn(src, area, unit, hot_side_counts=False)
                elif area.ability_id == "insect_plague":
                    self._trigger_insect_plague_area(src, area, only_unit=unit)
                elif area.ability_id == "cloudkill":
                    self._trigger_cloudkill_area(src, area, only_unit=unit)
                elif area.ability_id == "blade_barrier":
                    self._trigger_blade_barrier_area(src, area, only_unit=unit)
                elif area.ability_id == "wall_of_thorns":
                    self._trigger_wall_of_thorns_area(src, area, only_unit=unit)
                elif area.ability_id == "guardian_of_faith":
                    self._trigger_guardian_of_faith(src, area, unit)
        from game_spells_l4_l6 import run_on_unit_moved
        run_on_unit_moved(self, unit)
        from game_spells_l7_l9 import run_on_unit_moved as _run_l7_l9_on_unit_moved
        _run_l7_l9_on_unit_moved(self, unit)
