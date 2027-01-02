"""Combat & tactical mixin for all nine SRD 5.2 Character Species (L1–L12).

Canonical source: Character Origins → Character Species, rules/SRD_CC_v5.2.pdf
pp. 83–86; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import facing_toward
from models import CombatTargetResult, DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import get_ability
from srd.c5_l3_spells import line_cells
from srd.c5_l4_l6_spells import cone_cells
from srd.c5_species import (
    SIZE_RANK,
    SPECIES_ABILITY_IDS,
    dragonborn_breath_damage_type,
    dragonborn_breath_dc,
    dragonborn_breath_dice,
    unit_species_id,
    unit_species_lineage,
)
from srd.dice import Dice, ability_modifier
from srd.feature_rules import incapacitated
from srd.grapple import distance as fp_dist
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


class C5SpeciesMixin:
    """Active abilities, on-hit choices, reactions, and lifecycle hooks for SRD 5.2 species."""

    def _resolve_c5_species_ability(
        self: GameSession,
        caster: Unit,
        ability,
        target_id: str | None = None,
        target: Vec2 | None = None,
        *,
        confirm: bool = False,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_species_ability

        return dispatch_c5_species_ability(
            self, caster, ability, target_id=target_id, target=target, confirm=confirm
        )

    # ------------------------------------------------------------------
    # Dragonborn — Breath Weapon (p. 84) & Draconic Flight L5 (p. 84)
    # ------------------------------------------------------------------

    def _consume_breath_weapon_action(self: GameSession, caster: Unit) -> None:
        """Breath Weapon replaces one attack in an Attack action, or spends the Action."""
        self._consume_attack_strike(caster)

    def _resolve_breath_weapon(
        self: GameSession,
        caster: Unit,
        ability,
        target: Vec2 | None,
        *,
        confirm: bool = False,
    ) -> GameState:
        if target is None:
            self.armed_action_id = "breath_weapon"
            self.selected_target_ids = []
            return self.to_state()
        if caster.feature_uses.get("breath_weapon", 0) <= 0:
            raise ValueError("No Breath Weapon uses remaining.")
        dtype = dragonborn_breath_damage_type(caster)
        dice_n = dragonborn_breath_dice(caster.class_level)
        dc = dragonborn_breath_dc(caster)
        self._offer_decision(
            caster,
            f"Breath Weapon ({dtype.title()})",
            f"Choose shape for {caster.name}'s {dice_n}d10 {dtype.title()} Breath Weapon (DEX DC {dc}, half on save).",
            kind="breath_weapon_shape",
            options=[
                DecisionOption(id="cone", label="15-ft Cone"),
                DecisionOption(id="line", label="30-ft Line (5 ft wide)"),
            ],
            data={"target": (target.x, target.y)},
        )
        return self.to_state()

    def _decide_breath_weapon_shape(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            self._disarm()
            return self.to_state()
        tx, ty = data["target"]
        origin = (caster.position.x, caster.position.y)
        if option.id == "line":
            raw_cells = line_cells(origin, (tx, ty), 6, self.grid)
            shape_label = "30-ft Line"
        else:
            raw_cells = cone_cells(origin, (tx, ty), 3, self.grid)
            shape_label = "15-ft Cone"
        cells = [(x, y) for x, y in raw_cells if (x, y) != origin]
        if not cells:
            cells = [(tx, ty)]
        self._consume_breath_weapon_action(caster)
        caster.feature_uses["breath_weapon"] = max(0, caster.feature_uses.get("breath_weapon", 1) - 1)
        caster.facing = facing_toward(origin, (tx, ty))
        self._status_break_invisibility(caster)
        dtype = dragonborn_breath_damage_type(caster)
        dice_n = dragonborn_breath_dice(caster.class_level)
        dc = dragonborn_breath_dc(caster)
        cell_set = set(cells)
        dice = Dice(self.rng)
        raw_total = dice.roll(dice_n, 10)
        hits = [
            u for u in self.units.values()
            if u.id != caster.id and u.controller != "scenery" and u.hp > 0
            and cell_set.intersection(u.occupied_cells())
        ]
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} exhales a {shape_label} of {dtype} ({dice_n}d10={raw_total}, DEX DC {dc}).",
        )
        results: list[CombatTargetResult] = []
        roster = list(self.units.values())
        for victim in hits:
            save = resolve_save(
                dice,
                target=victim,
                score=victim.dexterity,
                dc=dc,
                ability="DEX",
                source=caster,
                units=roster,
                botanical_context=self.botanical_context,
            )
            dmg = raw_total // 2 if save.success else raw_total
            if hasattr(self, "_l6_12_save_damage"):
                dmg = self._l6_12_save_damage(
                    victim,
                    raw_total,
                    save_ability="DEX",
                    save_succeeded=save.success,
                    half_on_save=True,
                    caster=caster,
                )
            dealt = self._hurt(victim, dmg, dice, damage_type=dtype, source=caster)
            results.append(
                CombatTargetResult(
                    unit_id=victim.id,
                    damage=dealt,
                    damage_type=dtype,
                    outcome="hit" if dealt > 0 else "miss",
                    save_success=save.success,
                    downed=victim.hp <= 0,
                )
            )
        self._disarm()
        self._queue_ability_playback(
            caster,
            hits[0] if hits else None,
            ability=get_ability("breath_weapon"),
            outcome="hit" if hits else "miss",
            damage=sum(r.damage for r in results),
            damage_type=dtype,
            impact=ImpactSpec(
                style="column",
                asset="breath_weapon",
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=tx, y=ty),
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[u.id for u in hits],
            target_results=results,
        )
        return self.to_state()

    def _resolve_draconic_flight(self: GameSession, caster: Unit, ability) -> GameState:
        if unit_species_id(caster) != "dragonborn" or caster.class_level < 5:
            raise ValueError("Draconic Flight requires a Level 5+ Dragonborn.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("draconic_flight", 0) <= 0:
            raise ValueError("No Draconic Flight uses remaining.")
        caster.bonus_available = False
        caster.feature_uses["draconic_flight"] -= 1
        remove_status(caster, spell="draconic_flight", source=caster.id)
        caster.status_sources.append({
            "spell": "draconic_flight",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["draconic_flight"],
            "rounds": 100,
            "concentration": False,
            "slot": 0,
        })
        caster.movement_mode = "flight"
        sync_status(caster)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} sprouts spectral wings (Draconic Flight: Fly Speed {caster.speed_feet} ft for 10 minutes).",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Dwarf — Stonecunning (p. 84)
    # ------------------------------------------------------------------

    def _resolve_stonecunning(self: GameSession, caster: Unit, ability) -> GameState:
        if unit_species_id(caster) != "dwarf":
            raise ValueError("Stonecunning requires a Dwarf.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("stonecunning", 0) <= 0:
            raise ValueError("No Stonecunning uses remaining.")
        caster.bonus_available = False
        caster.feature_uses["stonecunning"] -= 1
        remove_status(caster, spell="stonecunning", source=caster.id)
        caster.status_sources.append({
            "spell": "stonecunning",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["stonecunning"],
            "rounds": 100,
            "concentration": False,
            "slot": 0,
        })
        if "tremorsense" not in caster.senses:
            caster.senses = [*caster.senses, "tremorsense"]
        sync_status(caster)
        # Immediately reveal grounded hidden/invisible creatures within 60 ft (12 squares).
        revealed = []
        for other in self.units.values():
            if other.id == caster.id or other.hp <= 0 or other.controller == "scenery":
                continue
            if other.flight_altitude_feet > 0 or other.hover_z > 0:
                continue
            if fp_dist(caster, other) <= 12 and ("hidden" in other.conditions or "invisible" in other.conditions):
                if caster.id not in other.revealed_to:
                    other.revealed_to = [*other.revealed_to, caster.id]
                    revealed.append(other.name)
        extra = f" Detected via tremors: {', '.join(revealed)}." if revealed else ""
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} activates Stonecunning (Tremorsense 60 ft for 10 minutes).{extra}",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Goliath — Cloud's Jaunt (p. 85) & Large Form L5 (p. 86)
    # ------------------------------------------------------------------

    def _resolve_clouds_jaunt(self: GameSession, caster: Unit, ability, target: Vec2 | None) -> GameState:
        if unit_species_id(caster) != "goliath" or unit_species_lineage(caster) != "cloud":
            raise ValueError("Cloud's Jaunt requires Cloud Giant Ancestry.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("giant_ancestry", 0) <= 0:
            raise ValueError("No Giant Ancestry uses remaining.")
        if target is None:
            raise ValueError("Choose an unoccupied tile within 30 feet.")
        dest = (target.x, target.y)
        if not self.grid.in_bounds(dest[0], dest[1]) or not self.grid.is_walkable(dest[0], dest[1]):
            raise ValueError("Destination tile is blocked.")
        if max(abs(dest[0] - caster.position.x), abs(dest[1] - caster.position.y)) > 6:
            raise ValueError("Cloud's Jaunt range is 30 feet (6 squares).")
        occupied = {
            cell for u in self.units.values()
            if u.id != caster.id and u.hp > 0
            for cell in u.occupied_cells()
        }
        new_cells = [
            (dest[0] + dx, dest[1] + dy)
            for dy in range(caster.footprint_h)
            for dx in range(caster.footprint_w)
        ]
        if any(not self.grid.in_bounds(cx, cy) or not self.grid.is_walkable(cx, cy) or (cx, cy) in occupied for cx, cy in new_cells):
            raise ValueError("Destination space is occupied or blocked.")
        caster.bonus_available = False
        caster.feature_uses["giant_ancestry"] -= 1
        caster.position.x, caster.position.y = dest[0], dest[1]
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} teleports via Cloud's Jaunt to ({dest[0]}, {dest[1]}).",
        )
        return self.to_state()

    def _resolve_large_form(self: GameSession, caster: Unit, ability) -> GameState:
        if unit_species_id(caster) != "goliath" or caster.class_level < 5:
            raise ValueError("Large Form requires a Level 5+ Goliath.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("large_form", 0) <= 0:
            raise ValueError("No Large Form uses remaining.")
        # Verify room for 2x2 footprint (same space rule as Enlarge, SRD p. 86).
        occupied = {
            cell for u in self.units.values()
            if u.id != caster.id and u.hp > 0
            for cell in u.occupied_cells()
        }
        ox, oy = caster.position.x, caster.position.y
        expanded_origin = None
        for cx, cy in ((ox, oy), (ox - 1, oy), (ox, oy - 1), (ox - 1, oy - 1)):
            cells = [(cx + dx, cy + dy) for dy in range(2) for dx in range(2)]
            if all(self.grid.in_bounds(x, y) and self.grid.is_walkable(x, y) and (x, y) not in occupied for x, y in cells):
                expanded_origin = (cx, cy)
                break
        if expanded_origin is None:
            raise ValueError("Not enough space to grow to Large size.")
        caster.bonus_available = False
        caster.feature_uses["large_form"] -= 1
        caster.spell_modifiers["large_form_backup"] = {
            "size": caster.size,
            "footprint_w": caster.footprint_w,
            "footprint_h": caster.footprint_h,
        }
        caster.position.x, caster.position.y = expanded_origin
        caster.size = "large"
        caster.footprint_w = 2
        caster.footprint_h = 2
        remove_status(caster, spell="large_form", source=caster.id)
        caster.status_sources.append({
            "spell": "large_form",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["large_form"],
            "rounds": 100,
            "concentration": False,
            "slot": 0,
        })
        caster.movement_remaining += 2.0
        sync_status(caster)
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} assumes Large Form (Large 2×2, +10 ft Speed, Advantage on Strength checks for 10 minutes).",
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Orc — Adrenaline Rush (p. 86) & Relentless Endurance (p. 86)
    # ------------------------------------------------------------------

    def _resolve_adrenaline_rush(self: GameSession, caster: Unit, ability) -> GameState:
        if unit_species_id(caster) != "orc":
            raise ValueError("Adrenaline Rush requires an Orc.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("adrenaline_rush", 0) <= 0:
            raise ValueError("No Adrenaline Rush uses remaining.")
        caster.bonus_available = False
        caster.feature_uses["adrenaline_rush"] -= 1
        gain_move = effective_speed(caster)
        caster.movement_remaining += gain_move
        temp = max(2, int(caster.proficiency_bonus or 2))
        if temp > caster.temp_hp:
            caster.temp_hp = temp
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} surges with Adrenaline Rush (Dash +{int(gain_move * 5)} ft, {temp} Temp HP).",
        )
        return self.to_state()

    def _species_relentless_endurance(
        self: GameSession,
        unit: Unit,
        *,
        hp_before: int,
        instant_death: bool,
    ) -> bool:
        """Orc Relentless Endurance (p. 86): drop to 1 HP instead of 0 (1/Long Rest)."""
        if instant_death or hp_before <= 0 or unit.hp > 0:
            return False
        if unit_species_id(unit) != "orc":
            return False
        if unit.feature_uses.get("relentless_endurance", 0) <= 0:
            return False
        unit.feature_uses["relentless_endurance"] -= 1
        unit.hp = 1
        unit.conditions = [c for c in unit.conditions if c not in {"unconscious", "downed"}]
        self._push_log(
            "heal",
            actor=unit.name,
            text=f"{unit.name}'s Relentless Endurance keeps them standing at 1 HP!",
        )
        return True

    # ------------------------------------------------------------------
    # Goliath on-hit & reaction triggers (Fire/Frost/Hill/Stone/Storm)
    # ------------------------------------------------------------------

    def _species_on_attack_hit(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        *,
        damage_dealt: int,
    ) -> int:
        """Apply Goliath Fire's Burn / Frost's Chill / Hill's Tumble on hit (auto-prompt or direct)."""
        if damage_dealt <= 0 or defender.hp <= 0 or unit_species_id(attacker) != "goliath":
            return 0
        if attacker.feature_uses.get("giant_ancestry", 0) <= 0:
            return 0
        lin = unit_species_lineage(attacker)
        if lin not in {"fire", "frost", "hill"}:
            return 0
        if lin == "hill" and SIZE_RANK.get(defender.size, 2) > SIZE_RANK["large"]:
            return 0
        # Only trigger if armed or via player opt-in decision when no decision is already pending.
        if attacker.controller == "player" and self.pending_decision is None:
            labels = {
                "fire": ("Fire's Burn", "Spend 1 Giant Ancestry use to deal +1d10 Fire damage."),
                "frost": ("Frost's Chill", "Spend 1 Giant Ancestry use to deal +1d6 Cold damage and −10 ft Speed."),
                "hill": ("Hill's Tumble", "Spend 1 Giant Ancestry use to knock the target Prone."),
            }
            title, prompt = labels[lin]
            self._offer_decision(
                attacker,
                title,
                f"{attacker.name} hit {defender.name}. {prompt}",
                kind="giant_ancestry_hit",
                options=[DecisionOption(id=f"use_{lin}", label=f"Use {title}")],
                data={"target_id": defender.id, "lineage": lin},
            )
        return 0

    def _decide_giant_ancestry_hit(self: GameSession, attacker: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        target = self.units.get(data["target_id"])
        lin = data["lineage"]
        if target is None or target.hp <= 0 or attacker.feature_uses.get("giant_ancestry", 0) <= 0:
            return self.to_state()
        attacker.feature_uses["giant_ancestry"] -= 1
        dice = Dice(self.rng)
        if lin == "fire":
            roll = dice.roll(1, 10)
            dealt = self._hurt(target, roll, dice, damage_type="fire", source=attacker)
            self._push_log("damage", actor=attacker.name, text=f"{attacker.name}'s Fire's Burn deals {dealt} Fire damage to {target.name}.")
        elif lin == "frost":
            roll = dice.roll(1, 6)
            dealt = self._hurt(target, roll, dice, damage_type="cold", source=attacker)
            remove_status(target, spell="frosts_chill", source=attacker.id)
            target.status_sources.append({
                "spell": "frosts_chill",
                "source": attacker.id,
                "side": attacker.controller,
                "conditions": ["frosts_chill"],
                "rounds": 1,
                "concentration": False,
                "slot": 0,
            })
            sync_status(target)
            self._push_log("damage", actor=attacker.name, text=f"{attacker.name}'s Frost's Chill deals {dealt} Cold damage to {target.name} (−10 ft Speed).")
        elif lin == "hill":
            if "prone" not in target.conditions:
                target.conditions = [*target.conditions, "prone"]
            self._push_log("buff", actor=attacker.name, text=f"{attacker.name}'s Hill's Tumble knocks {target.name} Prone!")
        return self.to_state()

    def _species_on_damage_reaction(
        self: GameSession,
        victim: Unit,
        source: Unit | None,
        amount: int,
    ) -> None:
        """Offer Goliath Stone's Endurance or Storm's Thunder Reaction when damaged (SRD pp. 85–86)."""
        if amount <= 0 or victim.hp <= 0 or victim.controller != "player":
            return
        if not victim.reaction_available or incapacitated(victim):
            return
        if self.pending_decision is not None:
            return
        if unit_species_id(victim) != "goliath":
            return
        if victim.feature_uses.get("giant_ancestry", 0) <= 0:
            return
        lin = unit_species_lineage(victim)
        if lin == "stone":
            self._offer_decision(
                victim,
                "Stone's Endurance",
                f"{victim.name} took {amount} damage. Spend Reaction & 1 Giant Ancestry use to reduce damage by 1d12 + CON?",
                kind="stones_endurance",
                options=[DecisionOption(id="use", label="Use Stone's Endurance")],
                data={"amount": amount},
            )
        elif lin == "storm" and source is not None and source.id != victim.id and source.hp > 0 and fp_dist(victim, source) <= 12:
            self._offer_decision(
                victim,
                "Storm's Thunder",
                f"{source.name} damaged {victim.name}. Spend Reaction & 1 Giant Ancestry use to deal 1d8 Thunder damage?",
                kind="storms_thunder",
                options=[DecisionOption(id="use", label="Use Storm's Thunder")],
                data={"source_id": source.id},
            )

    def _decide_stones_endurance(self: GameSession, victim: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        if not victim.reaction_available or victim.feature_uses.get("giant_ancestry", 0) <= 0:
            return self.to_state()
        victim.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(victim, "Reaction")
        victim.feature_uses["giant_ancestry"] -= 1
        dice = Dice(self.rng)
        reduction = max(1, dice.roll(1, 12) + ability_modifier(victim.constitution))
        restored = min(int(data.get("amount", 0)), reduction)
        victim.hp = min(victim.hp_max, victim.hp + restored)
        self._push_log(
            "buff",
            actor=victim.name,
            text=f"{victim.name} uses Stone's Endurance, reducing damage by {restored} HP (rolled {reduction}).",
        )
        return self.to_state()

    def _decide_storms_thunder(self: GameSession, victim: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        attacker = self.units.get(data["source_id"])
        if attacker is None or attacker.hp <= 0 or not victim.reaction_available or victim.feature_uses.get("giant_ancestry", 0) <= 0:
            return self.to_state()
        victim.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(victim, "Reaction")
        victim.feature_uses["giant_ancestry"] -= 1
        dice = Dice(self.rng)
        roll = dice.roll(1, 8)
        dealt = self._hurt(attacker, roll, dice, damage_type="thunder", source=victim)
        self._push_log(
            "damage",
            actor=victim.name,
            text=f"{victim.name} retaliates with Storm's Thunder, dealing {dealt} Thunder damage to {attacker.name}.",
        )
        return self.to_state()

    def _species_cleanup_expired(self: GameSession, unit: Unit) -> None:
        """Restore Goliath Large Form footprint & Dragonborn Draconic Flight if ended/incapacitated."""
        if "large_form" not in unit.conditions and "large_form_backup" in unit.spell_modifiers:
            backup = unit.spell_modifiers.pop("large_form_backup")
            unit.size = backup.get("size", "medium")
            unit.footprint_w = int(backup.get("footprint_w", 1))
            unit.footprint_h = int(backup.get("footprint_h", 1))
        if "draconic_flight" in unit.conditions and incapacitated(unit):
            remove_status(unit, spell="draconic_flight")
            sync_status(unit)
            if "fly" not in unit.conditions:
                unit.movement_mode = "ground"
                unit.flight_altitude_feet = 0
        if "stonecunning" not in unit.conditions and "tremorsense" in unit.senses:
            unit.senses = [s for s in unit.senses if s != "tremorsense"]
