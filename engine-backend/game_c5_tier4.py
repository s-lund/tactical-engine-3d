"""Combat & tactical mixin for SRD 5.2 Levels 13–20 (Tier 4) features, Epic Boons & L7–L9 spells.

Canonical source: Classes (pp. 27–83), Feats → Epic Boon Feats (p. 88),
Spell Descriptions (pp. 108–176), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from combat import chebyshev_distance, facing_toward
from los import has_los, occluder_cells
from models import AreaEffect, CombatTargetResult, DecisionOption, GameState, ImpactSpec, Unit, Vec2, Vec3
from runtime_ids import new_id
from srd.abilities import get_ability, unit_spell_save_dc
from srd.c5_l6_12_classes import (
    aura_radius_squares,
    druid_land_type,
    in_paladin_aura,
    is_sculpted_target,
    l6_12_condition_immune,
)
from srd.c5_monk import focus_save_dc
from srd.c5_tier4 import (
    TIER4_ALL_ACTIVE_IDS,
    TIER4_AREAS,
    WISH_DUPLICATE_SPELLS,
    has_archdruid,
    has_dragon_wings,
    has_holy_nimbus,
    has_hurl_through_hell,
    has_intimidating_presence,
    has_natures_sanctuary,
    has_natures_veil,
    has_overchannel,
    has_peerless_skill,
    has_perfect_focus,
    has_persistent_rage,
    has_quivering_palm,
    has_superior_defense,
    has_superior_hunters_defense,
    has_superior_inspiration,
    has_survivor,
    has_words_of_creation,
    holy_nimbus_active,
    holy_nimbus_radiant_damage,
    overchannel_armed,
    tier4_meta,
    tick_studied_attacks_turn_end,
    unit_in_dim_or_dark,
    update_tier4_meta,
)
from srd.c5_warlock import pact_slot_profile
from srd.dice import Dice, ability_modifier
from srd.feature_rules import has_feat, incapacitated
from srd.grapple import distance as fp_dist
from srd.hide import observer_can_see, would_have_los
from srd.saves import resolve_save
from srd.sheets import apply_sheet, range_squares
from srd.spell_access import SPELLS
from srd.status import remove_status, sync_status
from srd.w4_wards import effective_creature_type

if TYPE_CHECKING:
    from game import GameSession


def _cube_cells(origin: tuple[int, int], size_tiles: int, grid: Any) -> list[Vec2]:
    ox, oy = origin
    half = size_tiles // 2
    start_x = ox - half
    start_y = oy - half
    out: list[Vec2] = []
    for x in range(start_x, start_x + size_tiles):
        for y in range(start_y, start_y + size_tiles):
            if 0 <= x < grid.width and 0 <= y < grid.height:
                out.append(Vec2(x=x, y=y))
    return out


def _sphere_cells(origin: tuple[int, int], radius_tiles: int, grid: Any) -> list[Vec2]:
    ox, oy = origin
    out: list[Vec2] = []
    for x in range(max(0, ox - radius_tiles), min(grid.width, ox + radius_tiles + 1)):
        for y in range(max(0, oy - radius_tiles), min(grid.height, oy + radius_tiles + 1)):
            if chebyshev_distance((ox, oy), (x, y)) <= radius_tiles:
                out.append(Vec2(x=x, y=y))
    return out


class C5Tier4Mixin:
    """Resolves Tier 4 (L13–L20) class features, Epic Boons, L7–L9 spells & combat lifecycle hooks."""

    # ------------------------------------------------------------------
    # Area shape & dispatch entrypoints
    # ------------------------------------------------------------------

    def _tier4_area_shape(self: GameSession, caster: Unit, ability: Any, aim: Vec2) -> list[Vec2] | None:
        aid = ability.id
        if aid not in TIER4_AREAS:
            return None
        pt = (aim.x, aim.y)
        if aid in {"natures_sanctuary", "move_natures_sanctuary"}:
            return _cube_cells(pt, 3, self.grid)  # 15-ft Cube (3x3)
        return None

    def _resolve_c5_tier4_ability(
        self: GameSession,
        caster: Unit,
        ability: Any,
        targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        aid = ability.id
        if aid not in TIER4_ALL_ACTIVE_IDS:
            return None
        if aid == "intimidating_presence":
            return self._resolve_intimidating_presence(caster, ability)
        if aid == "natures_sanctuary":
            return self._resolve_natures_sanctuary(caster, ability, aim=aim)
        if aid == "move_natures_sanctuary":
            return self._resolve_move_natures_sanctuary(caster, ability, aim=aim)
        if aid == "nature_magician":
            return self._resolve_nature_magician(caster, ability)
        if aid == "quivering_palm_end":
            return self._resolve_quivering_palm_end(caster, ability)
        if aid == "superior_defense":
            return self._resolve_superior_defense(caster, ability)
        if aid == "holy_nimbus":
            return self._resolve_holy_nimbus(caster, ability)
        if aid == "end_holy_nimbus":
            return self._resolve_end_holy_nimbus(caster, ability)
        if aid == "natures_veil":
            return self._resolve_natures_veil(caster, ability)
        if aid == "dragon_wings":
            return self._resolve_dragon_wings(caster, ability)
        if aid == "end_dragon_wings":
            return self._resolve_end_dragon_wings(caster, ability)
        if aid == "overchannel":
            return self._resolve_overchannel(caster, ability)
        if aid in {"font_convert_slot_7", "font_convert_slot_8", "font_convert_slot_9"}:
            return self._resolve_font_convert_high(caster, ability)
        if aid == "merge_with_shadows":
            return self._resolve_merge_with_shadows(caster, ability)
        if aid == "blink_steps":
            return self._resolve_blink_steps(caster, ability, aim)
        if aid == "end_etherealness":
            return self._resolve_end_etherealness(caster, ability)
        if aid == "etherealness":
            return self._resolve_etherealness(caster, ability)
        return None

    # ------------------------------------------------------------------
    # Tier-4 Class Features & Epic Boons
    # ------------------------------------------------------------------

    def _resolve_intimidating_presence(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Barbarian → Berserker → Level 14: Intimidating Presence (SRD 5.2 p. 30)."""
        if not has_intimidating_presence(caster):
            raise ValueError("Requires Berserker Barbarian level 14.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        free_uses = caster.feature_uses.get("intimidating_presence", 0)
        if free_uses > 0:
            caster.feature_uses["intimidating_presence"] = free_uses - 1
        elif caster.feature_uses.get("rage", 0) > 0:
            caster.feature_uses["rage"] -= 1
        else:
            raise ValueError("No Intimidating Presence or Rage uses remaining.")
        caster.bonus_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(caster, "Bonus Action")
        self._disarm()
        dc = 8 + ability_modifier(caster.strength) + caster.proficiency_bonus
        dice = Dice(self.rng)
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        victims = [
            u for u in self.units.values()
            if u.id != caster.id and u.controller != caster.controller and u.controller != "scenery"
            and u.hp > 0 and not u.dead and fp_dist(caster, u) <= 6
        ]
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} unleashes Intimidating Presence (30-ft Emanation, WIS DC {dc}).",
        )
        for victim in victims:
            immune = "frightened" in victim.condition_immunities or l6_12_condition_immune(victim, "frightened", self.units.values())
            save = self._l6_12_resolve_save(victim, score=victim.wisdom, dc=dc, ability="WIS", condition="frightened", source=caster, dice=dice)
            if not save.success and not immune:
                remove_status(victim, spell="intimidating_presence", source=caster.id)
                victim.status_sources.append({
                    "spell": "intimidating_presence",
                    "source": caster.id,
                    "side": caster.controller,
                    "conditions": ["frightened"],
                    "rounds": 10,
                    "dc": dc,
                })
                victim.frightened_of = caster.id
                sync_status(victim)
                self._push_log("save", actor=caster.name, target=victim.name, text=f"{victim.name} fails WIS save ({save.total} vs DC {dc}) and is Frightened for 1 minute.")
            else:
                self._push_log("save", actor=caster.name, target=victim.name, text=f"{victim.name} resists Intimidating Presence ({save.total} vs DC {dc}).")
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="sound", asset="intimidating_presence", origin=origin, target=origin),
        )
        return self.to_state()

    def _resolve_natures_sanctuary(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Druid → Circle of the Land → Level 14: Nature's Sanctuary (SRD 5.2 p. 46)."""
        if not has_natures_sanctuary(caster):
            raise ValueError("Requires Circle of the Land Druid level 14.")
        if aim is None:
            raise ValueError("Choose a center point within 120 feet for Nature's Sanctuary.")
        cells = _cube_cells((aim.x, aim.y), 3, self.grid)
        self._spend_cast(caster, ability)
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "natures_sanctuary"]
        land = druid_land_type(caster) or "arid"
        area = AreaEffect(
            id=new_id(),
            ability_id="natures_sanctuary",
            source_id=caster.id,
            origin=aim,
            tiles=cells,
            slot_level=0,
            meta={"non_concentration": True, "rounds": 10, "land": land},
        )
        caster.area_effects.append(area)
        self._refresh_area_projection()
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons Nature's Sanctuary (15-ft Cube, Half Cover & {land.title()} Resistance).",
        )
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="natures_sanctuary", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
        )
        return self.to_state()

    def _resolve_move_natures_sanctuary(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a new center for Nature's Sanctuary.")
        existing = next((a for a in caster.area_effects if a.ability_id == "natures_sanctuary"), None)
        if existing is None:
            raise ValueError("Nature's Sanctuary is not active.")
        if chebyshev_distance((existing.origin.x, existing.origin.y), (aim.x, aim.y)) > 12:
            raise ValueError("Nature's Sanctuary can move at most 60 feet.")
        if chebyshev_distance((caster.position.x, caster.position.y), (aim.x, aim.y)) > 24:
            raise ValueError("Nature's Sanctuary must stay within 120 feet of you.")
        self._spend_cast(caster, ability)
        existing.origin = aim
        existing.tiles = _cube_cells((aim.x, aim.y), 3, self.grid)
        self._refresh_area_projection()
        self._disarm()
        self._push_log("buff", actor=caster.name, text=f"{caster.name} moves Nature's Sanctuary to ({aim.x}, {aim.y}).")
        return self.to_state()

    def _resolve_nature_magician(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Druid → Level 20: Archdruid — Nature Magician (SRD 5.2 p. 43)."""
        if not has_archdruid(caster):
            raise ValueError("Requires Druid level 20 (Archdruid).")
        ws = caster.feature_uses.get("wild_shape", 0)
        if ws <= 0:
            raise ValueError("Requires at least 1 Wild Shape use.")
        if caster.feature_uses.get("nature_magician", 0) <= 0:
            raise ValueError("Nature Magician has already been used since your last Long Rest.")
        from feature_choices import choose
        opts = [
            DecisionOption(id=str(k), label=f"Spend {k} Wild Shape → Level {2 * k} Spell Slot")
            for k in range(1, min(4, ws) + 1)
        ]
        choice, _ = choose(
            caster, "nature_magician", "Archdruid: Nature Magician",
            f"Convert Wild Shape uses ({ws} left) into one spell slot of level 2 × uses:",
            opts,
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        k = int(choice)
        rank = 2 * k
        self._spend_cast(caster, ability)
        caster.feature_uses["wild_shape"] -= k
        setattr(caster, f"spell_slots_{rank}", getattr(caster, f"spell_slots_{rank}", 0) + 1)
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} converts {k} Wild Shape use(s) into a Level {rank} spell slot via Nature Magician!",
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="nature_magician", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_quivering_palm_end(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Monk → Warrior of the Open Hand → Level 17: Quivering Palm (SRD 5.2 p. 52)."""
        tid = str(tier4_meta(caster).get("quivering_palm_target", "") or "")
        target = self.units.get(tid)
        if target is None or target.hp <= 0 or target.dead:
            raise ValueError("No living creature is marked with Quivering Palm.")
        self._spend_cast(caster, ability)
        update_tier4_meta(caster, quivering_palm_target=None)
        dc = focus_save_dc(caster)
        dice = Dice(self.rng)
        save = self._l6_12_resolve_save(target, score=target.constitution, dc=dc, ability="CON", source=caster, dice=dice)
        raw = dice.roll(10, 12)
        dmg = raw // 2 if save.success else raw
        dealt = self._hurt(target, dmg, dice, damage_type="force", source=caster)
        self._disarm()
        note = "saves for half" if save.success else "fails CON save"
        self._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
            text=f"{caster.name} ends Quivering Palm vibrations on {target.name}: {note} ({save.total} vs DC {dc}) for {dealt} Force damage!",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit", damage=dealt, damage_type="force",
            impact=ImpactSpec(style="column", asset="quivering_palm", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_superior_defense(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Monk → Level 18: Superior Defense (SRD 5.2 p. 52)."""
        if not has_superior_defense(caster):
            raise ValueError("Requires Monk level 18.")
        if caster.feature_uses.get("focus_points", 0) < 3:
            raise ValueError("Superior Defense requires 3 Focus Points.")
        self._spend_cast(caster, ability)
        self._set_timed(caster, "superior_defense", 10)
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} activates Superior Defense (3 FP): Resistance to all damage except Force for 1 minute.",
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="superior_defense", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_holy_nimbus(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Paladin → Oath of Devotion → Level 20: Holy Nimbus (SRD 5.2 p. 56)."""
        if not has_holy_nimbus(caster):
            raise ValueError("Requires Oath of Devotion Paladin level 20.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        free_uses = caster.feature_uses.get("holy_nimbus", 0)
        if free_uses > 0:
            caster.feature_uses["holy_nimbus"] = free_uses - 1
        elif caster.spell_slots_5 > 0:
            caster.spell_slots_5 -= 1
        else:
            raise ValueError("No Holy Nimbus use or Level 5 spell slot remaining.")
        caster.bonus_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(caster, "Bonus Action")
        self._set_timed(caster, "holy_nimbus", 100)
        self._disarm()
        dmg = holy_nimbus_radiant_damage(caster)
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} ignites Holy Nimbus (10 min): Holy Ward vs Fiends/Undead, {dmg} Radiant aura damage, and bright Sunlight!",
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="holy_nimbus", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_end_holy_nimbus(self: GameSession, caster: Unit, ability: Any) -> GameState:
        caster.conditions = [c for c in caster.conditions if c != "holy_nimbus"]
        caster.timed_conditions.pop("holy_nimbus", None)
        self._disarm()
        self._push_log("buff", actor=caster.name, text=f"{caster.name} dismisses Holy Nimbus.")
        return self.to_state()

    def _resolve_natures_veil(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Ranger → Level 14: Nature's Veil (SRD 5.2 p. 59)."""
        if not has_natures_veil(caster):
            raise ValueError("Requires Ranger level 14.")
        self._spend_cast(caster, ability)
        self._set_timed(caster, "invisible", 2)
        self._set_timed(caster, "natures_veil", 2)
        self._disarm()
        self._push_log("buff", actor=caster.name, attack_name=ability.label, text=f"{caster.name} vanishes with Nature's Veil (Invisible until end of next turn).")
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="natures_veil", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_dragon_wings(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Sorcerer → Draconic Sorcery → Level 14: Dragon Wings (SRD 5.2 p. 70)."""
        if not has_dragon_wings(caster):
            raise ValueError("Requires Draconic Sorcery Sorcerer level 14.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        free_uses = caster.feature_uses.get("dragon_wings", 0)
        if free_uses > 0:
            caster.feature_uses["dragon_wings"] = free_uses - 1
        elif caster.feature_uses.get("sorcery_points", 0) >= 3:
            caster.feature_uses["sorcery_points"] -= 3
        else:
            raise ValueError("No Dragon Wings use or 3 Sorcery Points remaining.")
        caster.bonus_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(caster, "Bonus Action")
        self._set_timed(caster, "dragon_wings", 600)
        self._set_timed(caster, "flying", 600)
        caster.movement_max = max(caster.movement_max, 12.0)
        caster.movement_remaining = max(caster.movement_remaining, 12.0)
        self._disarm()
        self._push_log("buff", actor=caster.name, attack_name=ability.label, text=f"{caster.name} manifests Dragon Wings (Fly Speed 60 ft for 1 hour).")
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="dragon_wings", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_end_dragon_wings(self: GameSession, caster: Unit, ability: Any) -> GameState:
        caster.conditions = [c for c in caster.conditions if c not in {"dragon_wings", "flying"}]
        caster.timed_conditions.pop("dragon_wings", None)
        caster.timed_conditions.pop("flying", None)
        caster.flight_altitude_feet = 0
        self._disarm()
        self._push_log("buff", actor=caster.name, text=f"{caster.name} dismisses Dragon Wings.")
        return self.to_state()

    def _resolve_overchannel(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Wizard → Evoker → Level 14: Overchannel (SRD 5.2 p. 82)."""
        if not has_overchannel(caster):
            raise ValueError("Requires Evoker Wizard level 14.")
        update_tier4_meta(caster, overchannel_armed=True)
        self._disarm()
        uses = int(caster.feature_uses.get("overchannel_uses", 0))
        note = "free first use" if uses == 0 else f"backlash {1 + uses}d12 Necrotic/slot level"
        self._push_log("buff", actor=caster.name, attack_name=ability.label, text=f"{caster.name} arms Overchannel ({note}) for the next Level 1–5 Wizard spell.")
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="overchannel", origin=pos, target=pos),
        )
        return self.to_state()

    def _tier4_apply_overchannel(
        self: GameSession,
        caster: Unit,
        ability: Any,
        dice: Dice,
        *,
        dice_count: int,
        die_sides: int,
    ) -> list[int] | None:
        """If Overchannel is armed on a L1–L5 Wizard spell, return maximized faces & apply backlash."""
        if not overchannel_armed(caster):
            return None
        rank = int(getattr(ability, "paid_slot_level", None) or getattr(ability, "slot_level", 0) or 0)
        entry = SPELLS.get(getattr(ability, "id", ""))
        if not (1 <= rank <= 5 and entry and "wizard" in entry.get("classes", [])):
            return None
        update_tier4_meta(caster, overchannel_armed=None)
        prior_uses = int(caster.feature_uses.get("overchannel_uses", 0))
        caster.feature_uses["overchannel_uses"] = prior_uses + 1
        if prior_uses >= 1:
            # SRD 5.2 p. 82: 2d12 per spell level on 2nd use, +1d12 per subsequent use; ignores Resistance/Immunity.
            backlash_dice = (1 + prior_uses) * rank
            backlash = dice.roll(backlash_dice, 12)
            caster.hp = max(0, caster.hp - backlash)
            if caster.hp <= 0:
                from srd.dying import mark_zero_hp
                mark_zero_hp(caster)
            self._push_log(
                "damage", actor=caster.name, target=caster.name, damage=backlash, attack_name="Overchannel Backlash",
                text=f"Overchannel backlash ({backlash_dice}d12) inflicts {backlash} unresistable Necrotic damage on {caster.name}!",
            )
        return [die_sides] * dice_count

    def _resolve_font_convert_high(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Sorcerer Font of Magic: convert L7/L8/L9 slot into 7/8/9 Sorcery Points (SRD p. 65)."""
        rank = int(ability.id.rsplit("_", 1)[1])
        cur = getattr(caster, f"spell_slots_{rank}", 0)
        if cur <= 0:
            raise ValueError(f"No Level {rank} spell slot remaining.")
        setattr(caster, f"spell_slots_{rank}", cur - 1)
        cap = max(1, caster.class_level)
        before = caster.feature_uses.get("sorcery_points", 0)
        caster.feature_uses["sorcery_points"] = min(cap, before + rank)
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} converts a Level {rank} slot into Sorcery Points ({before} → {caster.feature_uses['sorcery_points']}/{cap}).",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Level 7–9 Spells
    # ------------------------------------------------------------------

    def _resolve_finger_of_death(self: GameSession, caster: Unit, ability: Any, target: Unit) -> GameState:
        """Finger of Death (L7 Necromancy, SRD 5.2 p. 131)."""
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        save = self._l6_12_resolve_save(target, score=target.constitution, dc=dc, ability="CON", source=caster, dice=dice)
        raw = dice.roll(7, 8) + 30
        dmg = raw // 2 if save.success else raw
        was_humanoid = effective_creature_type(target) == "humanoid"
        dealt = self._hurt(target, dmg, dice, damage_type="necrotic", source=caster)
        note = "saves for half" if save.success else "fails CON save"
        self._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
            text=f"{caster.name} casts Finger of Death on {target.name}: {note} ({save.total} vs DC {dc}) for {dealt} Necrotic damage!",
        )
        if was_humanoid and (target.hp <= 0 or target.dead):
            z_id = f"zombie_{new_id()[:6]}"
            zombie = apply_sheet(Unit(
                id=z_id, name=f"{target.name} (Zombie)", kind="skeleton",
                controller=caster.controller, position=target.position.model_copy(deep=True),
                summon_kind="undead", summon_owner_id=caster.id,
            ))
            zombie.creature_type = "undead"
            zombie.hp = zombie.hp_max = 22
            zombie.armor_class = zombie.melee_defense = 8
            self.units[z_id] = zombie
            self._push_log("spell", actor=caster.name, text=f"{target.name} rises as a Zombie under {caster.name}'s command!")
        self._disarm()
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit", damage=dealt, damage_type="necrotic",
            impact=ImpactSpec(style="column", asset="finger_of_death", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_forcecage(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Forcecage (L7 Evocation, SRD 5.2 p. 133)."""
        if aim is None:
            raise ValueError("Choose a center point within 100 feet for Forcecage.")
        cells = _cube_cells((aim.x, aim.y), 4, self.grid)
        cell_set = {(t.x, t.y) for t in cells}
        self._spend_cast(caster, ability)
        trapped = [
            u for u in self.units.values()
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and set(u.occupied_cells()).intersection(cell_set)
        ]
        self._begin_concentration(caster, ability, trapped or [caster])
        area = AreaEffect(
            id=new_id(), ability_id="forcecage", source_id=caster.id,
            origin=aim, tiles=cells, slot_level=ability.slot_level,
        )
        caster.area_effects = [
            *[a for a in caster.area_effects if a.meta.get("non_concentration")],
            area,
        ]
        for u in trapped:
            self._add_status(caster, u, "forcecage", ["restrained"], concentration=True)
        self._refresh_area_projection()
        self._disarm()
        self._push_log("spell", actor=caster.name, attack_name=ability.label, text=f"{caster.name} encloses the area in an invisible Forcecage ({len(trapped)} creature(s) trapped).")
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="forcecage", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
        )
        return self.to_state()

    def _resolve_etherealness(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Etherealness (L7 Conjuration, SRD 5.2 p. 129)."""
        self._spend_cast(caster, ability)
        self._set_timed(caster, "etherealness", 4800)
        self._set_timed(caster, "invisible", 4800)
        if "end_etherealness" not in caster.granted_abilities:
            caster.granted_abilities = [*caster.granted_abilities, "end_etherealness"]
        self._disarm()
        self._push_log("buff", actor=caster.name, attack_name=ability.label, text=f"{caster.name} steps into the Border Ethereal (Etherealness).")
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="etherealness", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_end_etherealness(self: GameSession, caster: Unit, ability: Any) -> GameState:
        caster.conditions = [c for c in caster.conditions if c not in {"etherealness", "invisible"}]
        caster.timed_conditions.pop("etherealness", None)
        caster.timed_conditions.pop("invisible", None)
        self._disarm()
        self._push_log("buff", actor=caster.name, text=f"{caster.name} returns from the Ethereal Plane.")
        return self.to_state()

    def _resolve_fire_storm(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Fire Storm (L7 Evocation, SRD 5.2 p. 131): 7d10 Fire DEX save, half on success."""
        if aim is None:
            raise ValueError("Choose a center point within 150 feet for Fire Storm.")
        cells = _cube_cells((aim.x, aim.y), 4, self.grid)
        cell_set = {(t.x, t.y) for t in cells}
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        raw = dice.roll(7, 10)
        bonus = self._l6_12_spell_damage_bonus(caster, ability.id, "fire", is_cantrip=False)
        victims = [
            u for u in self.units.values()
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and set(u.occupied_cells()).intersection(cell_set)
        ]
        results: list[CombatTargetResult] = []
        total_dmg = 0
        for victim in victims:
            save = self._l6_12_resolve_save(victim, score=victim.dexterity, dc=dc, ability="DEX", source=caster, dice=dice)
            dmg = self._l6_12_save_damage(victim, raw + bonus, save_ability="DEX", save_succeeded=save.success, half_on_save=True, caster=caster)
            dealt = self._hurt(victim, dmg, dice, damage_type="fire", source=caster)
            total_dmg += dealt
            results.append(CombatTargetResult(unit_id=victim.id, damage=dealt, damage_type="fire", outcome="hit", downed=victim.hp <= 0))
            self._push_log("damage", actor=caster.name, target=victim.name, damage=dealt, attack_name=ability.label,
                           text=f"Fire Storm: {victim.name} {'saves for half' if save.success else 'fails DEX save'} ({save.total} vs DC {dc}) for {dealt} Fire damage.")
        self._disarm()
        self._queue_ability_playback(
            caster, victims[0] if victims else caster, ability=ability, outcome="hit", damage=total_dmg, damage_type="fire",
            impact=ImpactSpec(style="column", asset="fire_storm", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
            target_results=results,
        )
        return self.to_state()

    def _resolve_power_word_stun(self: GameSession, caster: Unit, ability: Any, target: Unit) -> GameState:
        """Power Word Stun (L8 Enchantment, SRD 5.2 p. 154)."""
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        if target.hp <= 150 and "stunned" not in target.condition_immunities:
            remove_status(target, spell="power_word_stun", source=caster.id)
            target.status_sources.append({
                "spell": "power_word_stun",
                "source": caster.id,
                "side": caster.controller,
                "conditions": ["stunned"],
                "rounds": 100,
                "dc": dc,
            })
            sync_status(target)
            msg = f"{caster.name} speaks Power Word Stun: {target.name} ({target.hp} HP <= 150) is Stunned (CON DC {dc} at end of each turn)!"
        else:
            self._set_timed(target, "speed_zero", 1)
            msg = f"{caster.name} speaks Power Word Stun: {target.name} has >150 HP — its Speed is 0 until {caster.name}'s next turn."
        self._disarm()
        self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label, text=msg)
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(style="sound", asset="power_word_stun", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_dominate_monster(self: GameSession, caster: Unit, ability: Any, target: Unit) -> GameState:
        """Dominate Monster (L8 Enchantment, SRD 5.2 p. 126)."""
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        fighting = target.controller != caster.controller
        immune = "charmed" in target.condition_immunities or l6_12_condition_immune(target, "charmed", self.units.values())
        save = self._l6_12_resolve_save(target, score=target.wisdom, dc=dc, ability="WIS", advantage=fighting, condition="charmed", source=caster, dice=dice)
        if not save.success and not immune:
            dur = 4800 if (getattr(ability, "paid_slot_level", None) or ability.slot_level) >= 9 else 600
            self._begin_concentration(caster, ability, [target])
            self._add_status(caster, target, "dominate_monster", ["charmed", "dominated"], concentration=True, rounds=dur, dc=dc)
            text = f"{caster.name} dominates {target.name} (WIS {save.total} vs DC {dc})!"
        else:
            text = f"{target.name} resists Dominate Monster ({save.total} vs DC {dc})."
        self._disarm()
        self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label, text=text)
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit" if not save.success else "miss",
            impact=ImpactSpec(style="buff", asset="dominate_monster", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_befuddlement(self: GameSession, caster: Unit, ability: Any, target: Unit) -> GameState:
        """Befuddlement (L8 Enchantment, SRD 5.2 p. 112): 10d12 Psychic INT save + blocks spells/Magic action."""
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        save = self._l6_12_resolve_save(target, score=target.intelligence, dc=dc, ability="INT", source=caster, dice=dice)
        raw = dice.roll(10, 12)
        dmg = raw // 2 if save.success else raw
        dealt = self._hurt(target, dmg, dice, damage_type="psychic", source=caster)
        if not save.success and target.hp > 0:
            self._add_status(caster, target, "befuddlement", ["befuddled"], concentration=False, rounds=100, dc=dc)
            note = "fails INT save — cannot cast spells or take Magic actions"
        else:
            note = "saves for half"
        self._disarm()
        self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                       text=f"Befuddlement: {target.name} {note} ({save.total} vs DC {dc}) for {dealt} Psychic damage.")
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit", damage=dealt, damage_type="psychic",
            impact=ImpactSpec(style="column", asset="befuddlement", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_sunburst(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Sunburst (L8 Evocation, SRD 5.2 p. 167): 12d6 Radiant + Blinded 1 min, Undead/Oozes Disadv."""
        if aim is None:
            raise ValueError("Choose a center point within 150 feet for Sunburst.")
        cells = _sphere_cells((aim.x, aim.y), 6, self.grid)
        cell_set = {(t.x, t.y) for t in cells}
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        raw = dice.roll(12, 6)
        bonus = self._l6_12_spell_damage_bonus(caster, ability.id, "radiant", is_cantrip=False)
        # Dispel any Darkness areas overlapping the sunburst.
        for unit in self.units.values():
            unit.area_effects = [
                a for a in unit.area_effects
                if a.ability_id != "darkness" or not {(t.x, t.y) for t in a.tiles}.intersection(cell_set)
            ]
        self._refresh_area_projection()
        victims = [
            u for u in self.units.values()
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and set(u.occupied_cells()).intersection(cell_set)
        ]
        results: list[CombatTargetResult] = []
        total_dmg = 0
        for victim in victims:
            ctype = effective_creature_type(victim)
            disadv = ctype in {"undead", "ooze"}
            save = self._l6_12_resolve_save(victim, score=victim.constitution, dc=dc, ability="CON", disadvantage=disadv, source=caster, dice=dice)
            dmg = self._l6_12_save_damage(victim, raw + bonus, save_ability="CON", save_succeeded=save.success, half_on_save=True, caster=caster)
            dealt = self._hurt(victim, dmg, dice, damage_type="radiant", source=caster)
            total_dmg += dealt
            if not save.success and not is_sculpted_target(caster, victim) and victim.hp > 0 and "blinded" not in victim.condition_immunities:
                remove_status(victim, spell="sunburst", source=caster.id)
                victim.status_sources.append({
                    "spell": "sunburst", "source": caster.id, "side": caster.controller,
                    "conditions": ["blinded"], "rounds": 10, "dc": dc,
                })
                sync_status(victim)
            results.append(CombatTargetResult(unit_id=victim.id, damage=dealt, damage_type="radiant", outcome="hit", downed=victim.hp <= 0))
            self._push_log("damage", actor=caster.name, target=victim.name, damage=dealt, attack_name=ability.label,
                           text=f"Sunburst: {victim.name} {'saves for half' if save.success else 'fails CON save & is Blinded'} ({save.total} vs DC {dc}) for {dealt} Radiant damage.")
        self._disarm()
        self._queue_ability_playback(
            caster, victims[0] if victims else caster, ability=ability, outcome="hit", damage=total_dmg, damage_type="radiant",
            impact=ImpactSpec(style="column", asset="sunburst", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
            target_results=results,
        )
        return self.to_state()

    def _resolve_power_word_heal(self: GameSession, caster: Unit, ability: Any, targets: list[Unit]) -> GameState:
        """Power Word Heal (L9 Enchantment, SRD 5.2 p. 154) + Bard L20 Words of Creation (p. 33)."""
        if not targets:
            raise ValueError("Choose a willing creature for Power Word Heal.")
        if len(targets) == 2:
            if not has_words_of_creation(caster):
                raise ValueError("Power Word Heal targets only one creature.")
            if fp_dist(targets[0], targets[1]) > 2:
                raise ValueError("Words of Creation requires the second target to be within 10 feet of the first.")
        self._spend_cast(caster, ability)
        total_healed = 0
        cured_conds = ("charmed", "frightened", "paralyzed", "poisoned", "stunned", "prone")
        for target in targets:
            was_down = target.hp <= 0
            healed = 0 if "healing_blocked" in target.conditions else max(0, target.hp_max - max(0, target.hp))
            target.hp = min(target.hp_max, max(0, target.hp) + healed)
            total_healed += healed
            for cond in cured_conds:
                remove_status(target, condition=cond)
            if was_down and target.hp > 0:
                self._stand_up(target)
            self._push_log("heal", actor=caster.name, target=target.name, heal=healed, attack_name=ability.label,
                           text=f"{caster.name} speaks Power Word Heal on {target.name}: restored {healed} HP (full) and cleared conditions!")
        self._disarm()
        self._queue_ability_playback(
            caster, targets[0], ability=ability, outcome="hit", heal=total_healed,
            impact=ImpactSpec(style="heal", asset="power_word_heal", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=targets[0].position.x, y=targets[0].position.y)),
            target_ids=[t.id for t in targets],
        )
        return self.to_state()

    def _resolve_power_word_kill(self: GameSession, caster: Unit, ability: Any, targets: list[Unit]) -> GameState:
        """Power Word Kill (L9 Enchantment, SRD 5.2 p. 154) + Bard L20 Words of Creation (p. 33)."""
        if not targets:
            raise ValueError("Choose a creature you can see for Power Word Kill.")
        if len(targets) == 2:
            if not has_words_of_creation(caster):
                raise ValueError("Power Word Kill targets only one creature.")
            if fp_dist(targets[0], targets[1]) > 2:
                raise ValueError("Words of Creation requires the second target to be within 10 feet of the first.")
        self._spend_cast(caster, ability)
        dice = Dice(self.rng)
        results: list[CombatTargetResult] = []
        total_dmg = 0
        for target in targets:
            if target.hp <= 100:
                slay_dmg = max(1, target.hp)
                target.hp = 0
                target.dead = True
                from srd.dying import mark_zero_hp
                mark_zero_hp(target)
                total_dmg += slay_dmg
                results.append(CombatTargetResult(unit_id=target.id, damage=slay_dmg, damage_type="psychic", outcome="hit", downed=True))
                self._push_log("damage", actor=caster.name, target=target.name, damage=slay_dmg, attack_name=ability.label,
                               text=f"{caster.name} speaks Power Word Kill: {target.name} (<= 100 HP) dies instantly!")
            else:
                raw = dice.roll(12, 12)
                dealt = self._hurt(target, raw, dice, damage_type="psychic", source=caster)
                total_dmg += dealt
                results.append(CombatTargetResult(unit_id=target.id, damage=dealt, damage_type="psychic", outcome="hit", downed=target.hp <= 0))
                self._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                               text=f"{caster.name} speaks Power Word Kill: {target.name} (> 100 HP) takes {dealt} Psychic damage!")
        self._disarm()
        self._check_combat_over()
        self._queue_ability_playback(
            caster, targets[0], ability=ability, outcome="hit", damage=total_dmg, damage_type="psychic",
            impact=ImpactSpec(style="sound", asset="power_word_kill", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=targets[0].position.x, y=targets[0].position.y)),
            target_ids=[t.id for t in targets], target_results=results,
        )
        return self.to_state()

    def _resolve_wish(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Wish (L9 Conjuration, SRD 5.2 p. 175) — duplicate L1–L8 spell or Major Party Restoration."""
        from feature_choices import choose
        choice, _ = choose(
            caster, "wish", "Wish — Shape Reality",
            "Choose a Level 1–8 spell to duplicate without slot/components, or invoke Major Wish Restoration:",
            [DecisionOption(id=oid, label=lbl) for oid, lbl in WISH_DUPLICATE_SPELLS],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        self._spend_cast(caster, ability)
        dice = Dice(self.rng)
        if choice == "wish_party_restore":
            healed_total = 0
            for ally in self.units.values():
                if ally.controller == caster.controller and not ally.dead:
                    gain = max(0, ally.hp_max - max(0, ally.hp))
                    ally.hp = ally.hp_max
                    healed_total += gain
                    for cond in ("blinded", "charmed", "deafened", "frightened", "paralyzed", "poisoned", "stunned", "befuddled"):
                        remove_status(ally, condition=cond)
            self._disarm()
            self._push_log("heal", actor=caster.name, heal=healed_total, attack_name="Wish",
                           text=f"{caster.name} casts Wish: the entire party is restored to full Hit Points and cleansed of all ailments!")
            pos = Vec2(x=caster.position.x, y=caster.position.y)
            self._queue_ability_playback(
                caster, caster, ability=ability, outcome="hit", heal=healed_total,
                impact=ImpactSpec(style="heal", asset="wish", origin=pos, target=pos),
            )
            return self.to_state()
        # Duplicate combat spell directly against nearest valid target/ally so Wish resolves cleanly in one action!
        hostiles = [u for u in self.units.values() if u.controller != caster.controller and u.controller != "scenery" and u.hp > 0 and not u.dead]
        allies = [u for u in self.units.values() if u.controller == caster.controller and u.hp > 0 and not u.dead]
        hostiles.sort(key=lambda u: fp_dist(caster, u))
        allies.sort(key=lambda u: u.hp - u.hp_max)
        if choice == "heal" and allies:
            tgt = allies[0]
            gain = min(70, max(0, tgt.hp_max - tgt.hp))
            tgt.hp = min(tgt.hp_max, tgt.hp + gain)
            for cond in ("blinded", "deafened", "poisoned"):
                remove_status(tgt, condition=cond)
            self._push_log("heal", actor=caster.name, target=tgt.name, heal=gain, attack_name="Wish (Heal)",
                           text=f"{caster.name}'s Wish duplicates Heal on {tgt.name}: +{gain} HP and cured conditions.")
        elif choice == "greater_restoration" and allies:
            tgt = allies[0]
            for cond in ("charmed", "petrified", "poisoned", "befuddled", "exhaustion"):
                remove_status(tgt, condition=cond)
            self._push_log("buff", actor=caster.name, target=tgt.name, attack_name="Wish (Greater Restoration)",
                           text=f"{caster.name}'s Wish duplicates Greater Restoration on {tgt.name}.")
        elif hostiles:
            tgt = hostiles[0]
            dc = unit_spell_save_dc(caster, "wish")
            if choice == "sunburst":
                raw = dice.roll(12, 6)
                for h in hostiles:
                    if fp_dist(tgt, h) <= 6:
                        sv = self._l6_12_resolve_save(h, score=h.constitution, dc=dc, ability="CON", source=caster, dice=dice)
                        dealt = self._hurt(h, raw // 2 if sv.success else raw, dice, damage_type="radiant", source=caster)
                        self._push_log("damage", actor=caster.name, target=h.name, damage=dealt, attack_name="Wish (Sunburst)",
                                       text=f"Wish (Sunburst): {h.name} takes {dealt} Radiant damage.")
            elif choice == "fire_storm":
                raw = dice.roll(7, 10)
                for h in hostiles:
                    if fp_dist(tgt, h) <= 4:
                        sv = self._l6_12_resolve_save(h, score=h.dexterity, dc=dc, ability="DEX", source=caster, dice=dice)
                        dealt = self._hurt(h, raw // 2 if sv.success else raw, dice, damage_type="fire", source=caster)
                        self._push_log("damage", actor=caster.name, target=h.name, damage=dealt, attack_name="Wish (Fire Storm)",
                                       text=f"Wish (Fire Storm): {h.name} takes {dealt} Fire damage.")
            elif choice == "finger_of_death":
                raw = dice.roll(7, 8) + 30
                sv = self._l6_12_resolve_save(tgt, score=tgt.constitution, dc=dc, ability="CON", source=caster, dice=dice)
                dealt = self._hurt(tgt, raw // 2 if sv.success else raw, dice, damage_type="necrotic", source=caster)
                self._push_log("damage", actor=caster.name, target=tgt.name, damage=dealt, attack_name="Wish (Finger of Death)",
                               text=f"Wish (Finger of Death): {tgt.name} takes {dealt} Necrotic damage.")
            elif choice == "power_word_stun":
                if tgt.hp <= 150 and "stunned" not in tgt.condition_immunities:
                    tgt.status_sources.append({"spell": "power_word_stun", "source": caster.id, "side": caster.controller, "conditions": ["stunned"], "rounds": 100, "dc": dc})
                    sync_status(tgt)
                else:
                    self._set_timed(tgt, "speed_zero", 1)
                self._push_log("spell", actor=caster.name, target=tgt.name, attack_name="Wish (Power Word Stun)",
                               text=f"Wish duplicates Power Word Stun on {tgt.name}!")
            elif choice == "dominate_monster":
                sv = self._l6_12_resolve_save(tgt, score=tgt.wisdom, dc=dc, ability="WIS", advantage=True, condition="charmed", source=caster, dice=dice)
                if not sv.success:
                    self._add_status(caster, tgt, "dominate_monster", ["charmed", "dominated"], concentration=False, rounds=600, dc=dc)
                self._push_log("spell", actor=caster.name, target=tgt.name, attack_name="Wish (Dominate Monster)",
                               text=f"Wish (Dominate Monster) on {tgt.name}: {'dominated' if not sv.success else 'resisted'}.")
        self._disarm()
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="wish", origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_weird(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Weird (L9 Illusion, SRD 5.2 p. 174): 30-ft Sphere WIS save 10d10 Psychic + Frightened (5d10/turn)."""
        if aim is None:
            raise ValueError("Choose a center point within 120 feet for Weird.")
        cells = _sphere_cells((aim.x, aim.y), 6, self.grid)
        cell_set = {(t.x, t.y) for t in cells}
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        victims = [
            u for u in self.units.values()
            if u.id != caster.id and u.controller != caster.controller and u.controller != "scenery"
            and u.hp > 0 and not u.dead and set(u.occupied_cells()).intersection(cell_set)
        ]
        frightened_targets: list[Unit] = []
        results: list[CombatTargetResult] = []
        total_dmg = 0
        raw = dice.roll(10, 10)
        for victim in victims:
            immune = "frightened" in victim.condition_immunities or l6_12_condition_immune(victim, "frightened", self.units.values())
            save = self._l6_12_resolve_save(victim, score=victim.wisdom, dc=dc, ability="WIS", condition="frightened", source=caster, dice=dice)
            dmg = raw // 2 if (save.success or immune) else raw
            dealt = self._hurt(victim, dmg, dice, damage_type="psychic", source=caster)
            total_dmg += dealt
            if not save.success and not immune and victim.hp > 0:
                frightened_targets.append(victim)
                self._add_status(caster, victim, "weird", ["frightened"], concentration=True, rounds=10, dc=dc)
                victim.frightened_of = caster.id
            results.append(CombatTargetResult(unit_id=victim.id, damage=dealt, damage_type="psychic", outcome="hit", downed=victim.hp <= 0))
            self._push_log("damage", actor=caster.name, target=victim.name, damage=dealt, attack_name=ability.label,
                           text=f"Weird: {victim.name} {'saves for half' if save.success else 'fails WIS save & is Frightened'} ({save.total} vs DC {dc}) for {dealt} Psychic damage.")
        if frightened_targets:
            self._begin_concentration(caster, ability, frightened_targets)
        self._disarm()
        self._queue_ability_playback(
            caster, victims[0] if victims else caster, ability=ability, outcome="hit", damage=total_dmg, damage_type="psychic",
            impact=ImpactSpec(style="column", asset="weird", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
            target_results=results,
        )
        return self.to_state()

    def _resolve_foresight(self: GameSession, caster: Unit, ability: Any, target: Unit) -> GameState:
        """Foresight (L9 Divination, SRD 5.2 p. 133): 8h Adv on D20 Tests, Disadv on attacks vs target."""
        self._spend_cast(caster, ability)
        self._set_timed(target, "foresight", 4800)
        self._disarm()
        self._push_log("buff", actor=caster.name, target=target.name, attack_name=ability.label,
                       text=f"{caster.name} bestows Foresight upon {target.name} (Advantage on D20 Tests, attackers have Disadvantage).")
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset="foresight", origin=Vec2(x=caster.position.x, y=caster.position.y), target=Vec2(x=target.position.x, y=target.position.y)),
        )
        return self.to_state()

    def _resolve_meteor_swarm(self: GameSession, caster: Unit, ability: Any, *, aim: Vec2 | None) -> GameState:
        """Meteor Swarm (L9 Evocation, SRD 5.2 p. 148): 20d6 Fire + 20d6 Bludgeoning DEX save (half on pass)."""
        if aim is None:
            raise ValueError("Choose a center point for Meteor Swarm.")
        cells = _sphere_cells((aim.x, aim.y), 4, self.grid)
        cell_set = {(t.x, t.y) for t in cells}
        self._spend_cast(caster, ability)
        dc = unit_spell_save_dc(caster, ability.id)
        dice = Dice(self.rng)
        fire_raw = dice.roll(20, 6) + self._l6_12_spell_damage_bonus(caster, ability.id, "fire", is_cantrip=False)
        bludg_raw = dice.roll(20, 6)
        victims = [
            u for u in self.units.values()
            if u.controller != "scenery" and u.hp > 0 and not u.dead
            and set(u.occupied_cells()).intersection(cell_set)
        ]
        results: list[CombatTargetResult] = []
        total_dmg = 0
        for victim in victims:
            save = self._l6_12_resolve_save(victim, score=victim.dexterity, dc=dc, ability="DEX", source=caster, dice=dice)
            f_dmg = self._l6_12_save_damage(victim, fire_raw, save_ability="DEX", save_succeeded=save.success, half_on_save=True, caster=caster)
            b_dmg = self._l6_12_save_damage(victim, bludg_raw, save_ability="DEX", save_succeeded=save.success, half_on_save=True, caster=caster)
            d1 = self._hurt(victim, f_dmg, dice, damage_type="fire", source=caster)
            d2 = self._hurt(victim, b_dmg, dice, damage_type="bludgeoning", source=caster) if victim.hp > 0 else 0
            dealt = d1 + d2
            total_dmg += dealt
            results.append(CombatTargetResult(unit_id=victim.id, damage=dealt, damage_type="fire", outcome="hit", downed=victim.hp <= 0))
            self._push_log("damage", actor=caster.name, target=victim.name, damage=dealt, attack_name=ability.label,
                           text=f"Meteor Swarm: {victim.name} {'saves for half' if save.success else 'fails DEX save'} ({save.total} vs DC {dc}) for {d1} Fire + {d2} Bludgeoning ({dealt} total)!")
        self._disarm()
        self._queue_ability_playback(
            caster, victims[0] if victims else caster, ability=ability, outcome="hit", damage=total_dmg, damage_type="fire",
            impact=ImpactSpec(style="column", asset="meteor_swarm", origin=Vec2(x=caster.position.x, y=caster.position.y), target=aim, tiles=cells),
            target_results=results,
        )
        return self.to_state()

    def _resolve_mass_heal(self: GameSession, caster: Unit, ability: Any) -> GameState:
        """Mass Heal (L9 Abjuration, SRD 5.2 p. 147): up to 700 HP across visible allies within 60 ft."""
        self._spend_cast(caster, ability)
        pool = 700
        allies = [
            u for u in self.units.values()
            if u.controller == caster.controller and not u.dead and fp_dist(caster, u) <= 12
        ]
        allies.sort(key=lambda u: u.hp - u.hp_max)
        total_healed = 0
        for ally in allies:
            if pool <= 0:
                break
            for cond in ("blinded", "deafened"):
                remove_status(ally, condition=cond)
            if "healing_blocked" in ally.conditions:
                continue
            missing = max(0, ally.hp_max - max(0, ally.hp))
            if missing <= 0:
                continue
            grant = min(pool, missing)
            was_down = ally.hp <= 0
            ally.hp = min(ally.hp_max, max(0, ally.hp) + grant)
            if was_down and ally.hp > 0:
                self._stand_up(ally)
            pool -= grant
            total_healed += grant
        self._disarm()
        self._push_log("heal", actor=caster.name, heal=total_healed, attack_name=ability.label,
                       text=f"{caster.name} casts Mass Heal: restores {total_healed} total Hit Points across {len(allies)} ally/allies and cures Blinded/Deafened!")
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit", heal=total_healed,
            impact=ImpactSpec(style="heal", asset="mass_heal", origin=pos, target=pos),
            target_ids=[a.id for a in allies],
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Initiative, Turn Start/End, On-Hit & Reaction Lifecycle Hooks
    # ------------------------------------------------------------------

    def _tier4_on_initiative(self: GameSession, unit: Unit) -> None:
        """Initiative-roll recoveries: Persistent Rage (L15), Superior Inspiration (L18),
        Perfect Focus (L15), Evergreen Wild Shape (L20), and Boon of Fate (L19).
        """
        from adventure.resources import feature_capacity
        caps = feature_capacity(unit)
        # Barbarian L15 Persistent Rage (p. 30): 1/LR regain all expended Rage uses on Initiative.
        if has_persistent_rage(unit) and unit.feature_uses.get("persistent_rage_recover", 0) > 0:
            max_rage = caps.get("rage", 5)
            if unit.feature_uses.get("rage", 0) < max_rage:
                unit.feature_uses["rage"] = max_rage
                unit.feature_uses["persistent_rage_recover"] = 0
                self._push_log("buff", actor=unit.name, text=f"{unit.name}'s Persistent Rage restores all {max_rage} Rage uses on Initiative!")
        # Bard L18 Superior Inspiration (p. 33): restore BI to 2 if < 2.
        if has_superior_inspiration(unit) and unit.feature_uses.get("bardic", 0) < 2:
            unit.feature_uses["bardic"] = min(caps.get("bardic", 2), 2)
            self._push_log("buff", actor=unit.name, text=f"{unit.name}'s Superior Inspiration restores Bardic Inspiration to {unit.feature_uses['bardic']}.")
        # Monk L15 Perfect Focus (p. 52): restore FP to 4 if <= 3.
        if has_perfect_focus(unit) and unit.feature_uses.get("focus_points", 0) <= 3:
            unit.feature_uses["focus_points"] = 4
            self._push_log("buff", actor=unit.name, text=f"{unit.name}'s Perfect Focus restores Focus Points to 4.")
        # Druid L20 Archdruid Evergreen Wild Shape (p. 43): regain 1 WS if at 0.
        if has_archdruid(unit) and unit.feature_uses.get("wild_shape", 0) == 0:
            unit.feature_uses["wild_shape"] = 1
            self._push_log("buff", actor=unit.name, text=f"{unit.name}'s Evergreen Wild Shape restores 1 Wild Shape use.")
        # Epic Boon: Boon of Fate (p. 88): recharges on Initiative.
        if has_feat(unit, "boon_of_fate"):
            unit.feature_uses["boon_of_fate"] = 1

    def _tier4_turn_start(self: GameSession, unit: Unit) -> None:
        """Start-of-turn Tier-4 triggers: Survivor Heroic Rally, Holy Nimbus aura damage, flag resets."""
        # Reset per-turn Tier-4 flags.
        unit.feature_uses.pop("arcane_apotheosis_used", None)
        unit.feature_uses.pop("combat_prowess_used", None)
        unit.feature_uses.pop("hurl_through_hell_turn_used", None)
        unit.feature_uses.pop("blink_steps_ready", None)
        unit.feature_uses.pop("blink_steps_auto", None)
        # Clear Paladin L15 Smite of Protection at start of Paladin's next turn.
        if "smite_of_protection" in unit.conditions:
            unit.conditions = [c for c in unit.conditions if c != "smite_of_protection"]
            unit.timed_conditions.pop("smite_of_protection", None)
        # Clear Staggering Blow / Sundering Blow from this Barbarian at start of Barbarian's next turn.
        for other in self.units.values():
            meta = tier4_meta(other)
            if isinstance(meta.get("staggering_blow"), dict) and meta["staggering_blow"].get("source") == unit.id:
                update_tier4_meta(other, staggering_blow=None)
                remove_status(other, spell="staggering_blow", source=unit.id)
            if isinstance(meta.get("sundering_blow"), dict) and meta["sundering_blow"].get("source") == unit.id:
                update_tier4_meta(other, sundering_blow=None)
        # Tick non-concentration Nature's Sanctuary areas owned by this unit.
        kept_areas = []
        for area in unit.area_effects:
            if area.ability_id == "natures_sanctuary":
                rem = int(area.meta.get("rounds", 10)) - 1
                if rem > 0:
                    area.meta["rounds"] = rem
                    kept_areas.append(area)
            else:
                kept_areas.append(area)
        if len(kept_areas) != len(unit.area_effects):
            unit.area_effects = kept_areas
            self._refresh_area_projection()
        # Champion Fighter L18 Survivor — Heroic Rally (p. 49): Bloodied & >= 1 HP → regain 5 + CON mod HP.
        if (
            has_survivor(unit)
            and 1 <= unit.hp <= (unit.hp_max // 2)
            and not unit.dead
            and "healing_blocked" not in unit.conditions
        ):
            heal_amt = max(1, 5 + ability_modifier(unit.constitution))
            gain = min(heal_amt, unit.hp_max - unit.hp)
            if gain > 0:
                unit.hp += gain
                self._push_log(
                    "heal", actor=unit.name, target=unit.name, heal=gain, attack_name="Heroic Rally",
                    text=f"{unit.name}'s Survivor (Heroic Rally) restores {gain} Hit Points ({unit.hp}/{unit.hp_max}).",
                )
        # Devotion Paladin L20 Holy Nimbus (p. 56): enemy starting turn in aura takes CHA + PB Radiant.
        if unit.hp > 0 and not unit.dead and unit.controller != "scenery":
            dice = Dice(self.rng)
            for pal in list(self.units.values()):
                if (
                    pal.id != unit.id
                    and pal.controller != unit.controller
                    and pal.controller != "scenery"
                    and holy_nimbus_active(pal)
                    and fp_dist(pal, unit) <= aura_radius_squares(pal)
                ):
                    dmg = holy_nimbus_radiant_damage(pal)
                    dealt = self._hurt(unit, dmg, dice, damage_type="radiant", source=pal)
                    self._push_log(
                        "damage", actor=pal.name, target=unit.name, damage=dealt, attack_name="Holy Nimbus",
                        text=f"{pal.name}'s Holy Nimbus sears {unit.name} for {dealt} Radiant damage!",
                    )
                    if unit.hp <= 0:
                        break

    def _tier4_turn_end(self: GameSession, unit: Unit) -> None:
        """End-of-turn Tier-4 triggers: Studied Attacks tick, repeat saves, Hurl Through Hell return."""
        tick_studied_attacks_turn_end(unit)
        # Hunter L15 Superior Hunter's Defense expires at end of current turn (any unit's turn).
        for other in self.units.values():
            if tier4_meta(other).get("superior_hunters_defense_types"):
                update_tier4_meta(other, superior_hunters_defense_types=None)
        # Warlock L14 Hurl Through Hell: banished target returns at end of Warlock's next turn.
        for other in self.units.values():
            ban = tier4_meta(other).get("hurl_banished")
            if isinstance(ban, dict) and ban.get("source") == unit.id:
                rem = int(ban.get("turns_left", 1)) - 1
                if rem <= 0:
                    update_tier4_meta(other, hurl_banished=None)
                    remove_status(other, spell="hurl_through_hell", source=unit.id)
                    self._push_log("spell", actor=other.name, text=f"{other.name} hurtles back from the Lower Planes!")
                else:
                    ban["turns_left"] = rem
                    update_tier4_meta(other, hurl_banished=ban)
        if unit.hp <= 0 or unit.dead:
            return
        dice = Dice(self.rng)
        # Repeat saves at end of victim's turn for Tier-4 class features (Intimidating Presence, Devious Strikes).
        # (Power Word Stun, Sunburst, and Weird repeat saves live in game_spells_l7_l9.)
        for eff in list(unit.status_sources):
            sp = eff.get("spell", "")
            dc = int(eff.get("dc", 15))
            src = self.units.get(eff.get("source", ""))
            if sp == "intimidating_presence":
                sv = self._l6_12_resolve_save(unit, score=unit.wisdom, dc=dc, ability="WIS", condition="frightened", source=src, dice=dice)
                if sv.success:
                    remove_status(unit, spell="intimidating_presence", source=eff.get("source"))
                    self._push_log("save", actor=unit.name, text=f"{unit.name} shakes off Intimidating Presence ({sv.total} vs DC {dc}).")
            elif sp == "cunning_strike_knock_out":
                sv = self._l6_12_resolve_save(unit, score=unit.constitution, dc=dc, ability="CON", source=src, dice=dice)
                if sv.success:
                    remove_status(unit, spell="cunning_strike_knock_out", source=eff.get("source"))
                    self._push_log("save", actor=unit.name, text=f"{unit.name} wakes up from Knock Out ({sv.total} vs DC {dc}).")
            elif sp in {"cunning_strike_obscure", "cunning_strike_daze"}:
                remove_status(unit, spell=sp, source=eff.get("source"))

    # ------------------------------------------------------------------
    # On-Hit & Reaction Offers (Hurl Through Hell, Quivering Palm, Superior Hunter's Defense)
    # ------------------------------------------------------------------

    def _tier4_offer_hurl_through_hell(self: GameSession, attacker: Unit, target: Unit) -> bool:
        """Fiend Warlock L14 Hurl Through Hell (SRD 5.2 p. 76): 1/turn on attack hit."""
        if (
            attacker.controller != "player"
            or not has_hurl_through_hell(attacker)
            or incapacitated(attacker)
            or target.hp <= 0
            or target.dead
            or attacker.feature_uses.get("hurl_through_hell_turn_used", 0)
            or self.pending_decision is not None
        ):
            return False
        free_left = attacker.feature_uses.get("hurl_through_hell", 0)
        _cnt, pact_rank = pact_slot_profile(attacker.class_level)
        pact_left = getattr(attacker, f"spell_slots_{pact_rank}", 0)
        if free_left <= 0 and pact_left <= 0:
            return False
        cost_txt = "free (1/Long Rest)" if free_left > 0 else f"1 Level {pact_rank} Pact slot"
        self._offer_decision(
            attacker,
            "Hurl Through Hell",
            f"Hit {target.name}! Spend {cost_txt} to hurl {target.name} through the Lower Planes (CHA save vs DC {unit_spell_save_dc(attacker, 'hex')}, 8d10 Psychic + banished until end of next turn)?",
            kind="hurl_through_hell",
            options=[DecisionOption(id="use", label=f"Hurl Through Hell ({cost_txt})")],
            data={"target_id": target.id},
        )
        return True

    def _decide_hurl_through_hell(self: GameSession, caster: Unit, option: Any, data: dict, action: Any) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self._advance_queue()
        target = self.units.get(data["target_id"])
        if target is None or target.hp <= 0 or target.dead:
            return self._advance_queue()
        free_left = caster.feature_uses.get("hurl_through_hell", 0)
        if free_left > 0:
            caster.feature_uses["hurl_through_hell"] = free_left - 1
        else:
            _cnt, pact_rank = pact_slot_profile(caster.class_level)
            cur = getattr(caster, f"spell_slots_{pact_rank}", 0)
            if cur <= 0:
                raise ValueError("No Hurl Through Hell use or Pact slot available.")
            setattr(caster, f"spell_slots_{pact_rank}", cur - 1)
        caster.feature_uses["hurl_through_hell_turn_used"] = 1
        dc = unit_spell_save_dc(caster, "hex")
        dice = Dice(self.rng)
        save = self._l6_12_resolve_save(target, score=target.charisma, dc=dc, ability="CHA", source=caster, dice=dice)
        if not save.success:
            is_fiend = effective_creature_type(target) == "fiend"
            dealt = 0
            if not is_fiend:
                dealt = self._hurt(target, dice.roll(8, 10), dice, damage_type="psychic", source=caster)
            if target.hp > 0:
                remove_status(target, spell="hurl_through_hell", source=caster.id)
                target.status_sources.append({
                    "spell": "hurl_through_hell", "source": caster.id, "side": caster.controller,
                    "conditions": ["incapacitated", "banished"], "rounds": 2, "dc": dc,
                })
                sync_status(target)
                update_tier4_meta(target, hurl_banished={"source": caster.id, "turns_left": 2})
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Hurl Through Hell",
                text=f"{caster.name} hurls {target.name} through the Lower Planes (CHA {save.total} vs DC {dc}): {dealt} Psychic damage & banished until end of next turn!",
            )
        else:
            self._push_log("save", actor=caster.name, target=target.name, text=f"{target.name} resists Hurl Through Hell (CHA {save.total} vs DC {dc}).")
        return self._advance_queue()

    def _tier4_offer_quivering_palm(self: GameSession, attacker: Unit, target: Unit) -> bool:
        """Open Hand Monk L17 Quivering Palm (SRD 5.2 p. 52): 4 FP on Unarmed Strike hit."""
        if (
            attacker.controller != "player"
            or not has_quivering_palm(attacker)
            or incapacitated(attacker)
            or target.hp <= 0
            or target.dead
            or attacker.feature_uses.get("focus_points", 0) < 4
            or self.pending_decision is not None
        ):
            return False
        self._offer_decision(
            attacker,
            "Quivering Palm",
            f"Unarmed Strike hit {target.name}! Spend 4 Focus Points to implant lethal vibrations (end with Action for CON DC {focus_save_dc(attacker)} or 10d12 Force)?",
            kind="quivering_palm_set",
            options=[DecisionOption(id="use", label="Set Quivering Palm (4 FP)")],
            data={"target_id": target.id},
        )
        return True

    def _decide_quivering_palm_set(self: GameSession, caster: Unit, option: Any, data: dict, action: Any) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self._advance_queue()
        target = self.units.get(data["target_id"])
        if target is None or target.hp <= 0 or caster.feature_uses.get("focus_points", 0) < 4:
            return self._advance_queue()
        caster.feature_uses["focus_points"] -= 4
        update_tier4_meta(caster, quivering_palm_target=target.id)
        self._push_log("buff", actor=caster.name, target=target.name, attack_name="Quivering Palm",
                       text=f"{caster.name} sets Quivering Palm vibrations inside {target.name} (4 FP).")
        return self._advance_queue()

    def _tier4_offer_superior_hunters_defense(
        self: GameSession, victim: Unit, amount: int, damage_type: str
    ) -> bool:
        """Hunter Ranger L15 Superior Hunter's Defense (SRD 5.2 p. 61): Reaction → Resistance until end of turn."""
        if (
            amount <= 0
            or victim.hp <= 0
            or victim.controller != "player"
            or not has_superior_hunters_defense(victim)
            or not victim.reaction_available
            or incapacitated(victim)
            or not damage_type
            or self.pending_decision is not None
        ):
            return False
        kind = damage_type.lower()
        existing = tier4_meta(victim).get("superior_hunters_defense_types") or []
        if kind in existing:
            return False
        self._offer_decision(
            victim,
            "Superior Hunter's Defense",
            f"{victim.name} took {amount} {kind} damage. Spend Reaction for Resistance to {kind} damage until the end of this turn (halving this hit)?",
            kind="superior_hunters_defense",
            options=[DecisionOption(id="use", label=f"Resist {kind.title()} (Reaction)")],
            data={"amount": amount, "damage_type": kind},
        )
        return True

    def _decide_superior_hunters_defense(self: GameSession, victim: Unit, option: Any, data: dict, action: Any) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or not victim.reaction_available:
            return self.to_state()
        victim.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(victim, "Reaction")
        kind = str(data["damage_type"]).lower()
        amount = int(data["amount"])
        cur = list(tier4_meta(victim).get("superior_hunters_defense_types") or [])
        if kind not in cur:
            cur.append(kind)
        update_tier4_meta(victim, superior_hunters_defense_types=cur)
        refund = amount - (amount // 2)
        victim.hp = min(victim.hp_max, victim.hp + refund)
        self._push_log(
            "buff", actor=victim.name, attack_name="Superior Hunter's Defense",
            text=f"{victim.name} uses Superior Hunter's Defense (Reaction): Resistance to {kind} damage until turn end (halved hit, +{refund} HP restored).",
        )
        return self.to_state()
