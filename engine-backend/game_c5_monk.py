"""Combat & tactical mixin for SRD 5.2 Monk & Warrior of the Open Hand (Levels 1–12).

Canonical source: Classes → Monk & Warrior of the Open Hand,
rules/SRD_CC_v5.2.pdf pp. 49–52; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import facing_toward, resolve_unit_attack
from models import CombatTargetResult, DecisionOption, GameState, Unit
from srd.abilities import get_ability
from srd.c5_monk import (
    MONK_ABILITY_IDS,
    focus_point_capacity,
    focus_save_dc,
    is_monk,
    martial_arts_die,
    monk_flurry_strike_count,
    monk_slow_fall_reduction,
    monk_unarmed_profile,
)
from srd.dice import Dice, ability_modifier
from srd.feature_rules import incapacitated, is_subclass
from srd.grapple import distance as fp_dist
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


class C5MonkMixin:
    """Monk combat abilities, Reactions (Deflect Attacks, Slow Fall), Stunning Strike & Open Hand."""

    def _resolve_c5_monk_ability(
        self: GameSession,
        caster: Unit,
        ability,
        target_id: str | None = None,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_monk_ability

        return dispatch_c5_monk_ability(self, caster, ability, target_id=target_id)

    # ------------------------------------------------------------------
    # Fleet Step L11 helper (SRD p. 52)
    # ------------------------------------------------------------------

    def _monk_fleet_step_trigger(self: GameSession, caster: Unit, *, used_step_of_wind: bool = False) -> None:
        """Open Hand L11 Fleet Step: any Bonus Action other than Step of the Wind also grants Step of the Wind."""
        if used_step_of_wind:
            return
        if is_monk(caster) and caster.class_level >= 11 and is_subclass(caster, "monk", "warrior_of_the_open_hand"):
            gain = effective_speed(caster)
            caster.movement_remaining += gain
            self._push_log(
                "buff",
                actor=caster.name,
                text=f"{caster.name}'s Fleet Step grants free Step of the Wind (Dash +{int(gain * 5)} ft).",
            )

    # ------------------------------------------------------------------
    # Martial Arts Strike & Flurry of Blows (+ Open Hand Technique)
    # ------------------------------------------------------------------

    def _resolve_monk_unarmed_bonus(
        self: GameSession,
        caster: Unit,
        target_id: str | None,
        *,
        strikes: int,
        is_flurry: bool,
    ) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if is_flurry and caster.feature_uses.get("focus_points", 0) < 1:
            raise ValueError("Flurry of Blows requires 1 Focus Point.")
        target = self.units.get(target_id or "")
        if target is None or target.hp <= 0 or target.controller == caster.controller:
            raise ValueError("Choose a living enemy within 5 feet.")
        if fp_dist(caster, target) > 1:
            raise ValueError("Target is out of Unarmed Strike reach (5 feet).")

        caster.bonus_available = False
        if is_flurry:
            caster.feature_uses["focus_points"] -= 1
        caster.facing = facing_toward(
            (caster.position.x, caster.position.y),
            (target.position.x, target.position.y),
        )
        self._status_break_invisibility(caster)

        profile = monk_unarmed_profile(caster, target)
        results: list[CombatTargetResult] = []
        any_hit = False
        total_damage = 0
        dice = Dice(self.rng)

        # Temporarily apply unarmed profile so resolve_unit_attack uses exact Monk stats.
        saved_fields = {
            k: getattr(caster, k)
            for k in (
                "attack_name", "attack_kind", "attack_bonus",
                "damage_dice", "damage_die", "damage_modifier", "damage_type",
                "range_feet", "weapon_properties",
            )
        }
        try:
            for k, v in profile.items():
                setattr(caster, k, v)
            for idx in range(strikes):
                if target.hp <= 0:
                    break
                res = resolve_unit_attack(
                    caster,
                    target,
                    dice,
                    list(self.units.values()),
                    botanical_context=self.botanical_context,
                )
                if res.outcome == "hit":
                    any_hit = True
                    dealt = self._hurt(
                        target,
                        res.damage,
                        dice,
                        damage_type=profile["damage_type"],
                        source=caster,
                        critical=res.critical,
                    )
                    total_damage += dealt
                    results.append(
                        CombatTargetResult(
                            unit_id=target.id,
                            damage=dealt,
                            damage_type=profile["damage_type"],
                            outcome="hit",
                            critical=res.critical,
                            downed=target.hp <= 0,
                        )
                    )
                    self._push_log(
                        "attack",
                        actor=caster.name,
                        text=(
                            f"{caster.name}'s {'Flurry of Blows' if is_flurry else 'Martial Arts Strike'} "
                            f"(#{idx + 1}) hits {target.name} ({res.d20_total} vs AC {res.target_ac}) "
                            f"for {dealt} {profile['damage_type']} damage."
                        ),
                    )
                else:
                    results.append(
                        CombatTargetResult(
                            unit_id=target.id,
                            damage=0,
                            damage_type=profile["damage_type"],
                            outcome="miss",
                            downed=target.hp <= 0,
                        )
                    )
                    self._push_log(
                        "attack",
                        actor=caster.name,
                        text=(
                            f"{caster.name}'s {'Flurry of Blows' if is_flurry else 'Martial Arts Strike'} "
                            f"(#{idx + 1}) misses {target.name} ({res.d20_total} vs AC {res.target_ac})."
                        ),
                    )
        finally:
            for k, v in saved_fields.items():
                setattr(caster, k, v)

        self._monk_fleet_step_trigger(caster)
        self._disarm()
        self._recompute_reachable(caster)
        self._queue_ability_playback(
            caster,
            target,
            ability=get_ability("flurry_of_blows" if is_flurry else "martial_arts_strike"),
            outcome="hit" if any_hit else "miss",
            damage=total_damage,
            damage_type=profile["damage_type"],
            target_results=results,
        )

        # Open Hand Technique (L3, SRD p. 52) on Flurry hit if target survived.
        if (
            is_flurry
            and any_hit
            and target.hp > 0
            and caster.class_level >= 3
            and is_subclass(caster, "monk", "warrior_of_the_open_hand")
            and self.pending_decision is None
        ):
            dc = focus_save_dc(caster)
            self._offer_decision(
                caster,
                "Open Hand Technique",
                f"{caster.name}'s Flurry hit {target.name}. Choose an Open Hand Technique (DC {dc}):",
                kind="open_hand_technique",
                options=[
                    DecisionOption(id="addle", label="Addle (no Opportunity Attacks)"),
                    DecisionOption(id="push", label=f"Push 15 ft (STR DC {dc})"),
                    DecisionOption(id="topple", label=f"Topple Prone (DEX DC {dc})"),
                ],
                data={"target_id": target.id, "dc": dc},
            )
        elif any_hit and target.hp > 0:
            if not (hasattr(self, "_tier4_offer_quivering_palm") and self._tier4_offer_quivering_palm(caster, target)):
                self._monk_offer_stunning_strike(caster, target)
        return self.to_state()

    def _decide_open_hand_technique(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        target = self.units.get(data["target_id"])
        if option.id == "skip" or target is None or target.hp <= 0:
            return self.to_state()
        dc = int(data["dc"])
        if option.id == "addle":
            remove_status(target, spell="open_hand_addle", source=caster.id)
            target.status_sources.append({
                "spell": "open_hand_addle",
                "source": caster.id,
                "side": caster.controller,
                "conditions": ["no_reactions"],
                "rounds": 1,
                "concentration": False,
                "slot": 0,
            })
            sync_status(target)
            self._push_log("buff", actor=caster.name, text=f"{caster.name}'s Open Hand Addle prevents {target.name} from making Opportunity Attacks.")
        elif option.id == "push":
            dice = Dice(self.rng)
            save = resolve_save(
                dice,
                target=target,
                score=target.strength,
                dc=dc,
                ability="STR",
                source=caster,
                units=list(self.units.values()),
                botanical_context=self.botanical_context,
            )
            if not save.success:
                dx = max(-1, min(1, target.position.x - caster.position.x))
                dy = max(-1, min(1, target.position.y - caster.position.y))
                if dx == 0 and dy == 0:
                    dy = -1
                occupied = {
                    cell for u in self.units.values()
                    if u.id != target.id and u.hp > 0
                    for cell in u.occupied_cells()
                }
                moved = 0
                for _ in range(3):
                    nx, ny = target.position.x + dx, target.position.y + dy
                    cells = [(nx + ox, ny + oy) for oy in range(target.footprint_h) for ox in range(target.footprint_w)]
                    if all(self.grid.is_walkable(cx, cy, occupied) for cx, cy in cells):
                        target.position.x, target.position.y = nx, ny
                        moved += 5
                    else:
                        break
                self._push_log("save", actor=caster.name, text=f"{target.name} fails STR DC {dc} and is pushed {moved} ft by Open Hand Push.")
            else:
                self._push_log("save", actor=caster.name, text=f"{target.name} succeeds on STR DC {dc} against Open Hand Push.")
        elif option.id == "topple":
            dice = Dice(self.rng)
            save = resolve_save(
                dice,
                target=target,
                score=target.dexterity,
                dc=dc,
                ability="DEX",
                source=caster,
                units=list(self.units.values()),
                botanical_context=self.botanical_context,
            )
            if not save.success:
                if "prone" not in target.conditions:
                    target.conditions = [*target.conditions, "prone"]
                self._push_log("save", actor=caster.name, text=f"{target.name} fails DEX DC {dc} and falls Prone from Open Hand Topple!")
            else:
                self._push_log("save", actor=caster.name, text=f"{target.name} succeeds on DEX DC {dc} against Open Hand Topple.")
        if target.hp > 0:
            self._monk_offer_stunning_strike(caster, target)
        return self.to_state()

    # ------------------------------------------------------------------
    # Patient Defense & Step of the Wind (+ L10 Heightened Focus)
    # ------------------------------------------------------------------

    def _resolve_patient_defense(self: GameSession, caster: Unit) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        fp = caster.feature_uses.get("focus_points", 0)
        if fp >= 1:
            extra = " (+2×MA die Temp HP)" if caster.class_level >= 10 else ""
            self._offer_decision(
                caster,
                "Patient Defense",
                f"Choose {caster.name}'s Patient Defense mode:",
                kind="patient_defense_mode",
                options=[
                    DecisionOption(id="free", label="Disengage (0 Focus Points)"),
                    DecisionOption(id="focus", label=f"Disengage + Dodge{extra} (1 Focus Point)"),
                ],
                data={},
            )
            return self.to_state()
        return self._apply_patient_defense(caster, spend_focus=False)

    def _decide_patient_defense_mode(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        return self._apply_patient_defense(caster, spend_focus=(option.id == "focus"))

    def _apply_patient_defense(self: GameSession, caster: Unit, *, spend_focus: bool) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if spend_focus and caster.feature_uses.get("focus_points", 0) < 1:
            raise ValueError("Not enough Focus Points.")
        caster.bonus_available = False
        self._set_timed(caster, "disengage", 1)
        notes = ["Disengage"]
        if spend_focus:
            caster.feature_uses["focus_points"] -= 1
            self._set_timed(caster, "dodge", 1)
            notes.append("Dodge")
            if caster.class_level >= 10:
                die = martial_arts_die(caster.class_level)
                thp = Dice(self.rng).roll(2, die)
                if thp > caster.temp_hp:
                    caster.temp_hp = thp
                notes.append(f"+{thp} Temp HP")
        self._disarm()
        self._push_log("buff", actor=caster.name, text=f"{caster.name} uses Patient Defense ({', '.join(notes)}).")
        self._monk_fleet_step_trigger(caster)
        self._recompute_reachable(caster)
        return self.to_state()

    def _resolve_step_of_the_wind(self: GameSession, caster: Unit) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        fp = caster.feature_uses.get("focus_points", 0)
        if fp >= 1:
            self._offer_decision(
                caster,
                "Step of the Wind",
                f"Choose {caster.name}'s Step of the Wind mode:",
                kind="step_of_wind_mode",
                options=[
                    DecisionOption(id="free", label="Dash (0 Focus Points)"),
                    DecisionOption(id="focus", label="Dash + Disengage + 2× Jump (1 Focus Point)"),
                ],
                data={},
            )
            return self.to_state()
        return self._apply_step_of_the_wind(caster, spend_focus=False)

    def _decide_step_of_wind_mode(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        return self._apply_step_of_the_wind(caster, spend_focus=(option.id == "focus"))

    def _apply_step_of_the_wind(self: GameSession, caster: Unit, *, spend_focus: bool) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if spend_focus and caster.feature_uses.get("focus_points", 0) < 1:
            raise ValueError("Not enough Focus Points.")
        caster.bonus_available = False
        gain = effective_speed(caster)
        caster.movement_remaining += gain
        notes = [f"Dash +{int(gain * 5)} ft"]
        if spend_focus:
            caster.feature_uses["focus_points"] -= 1
            self._set_timed(caster, "disengage", 1)
            notes.append("Disengage + 2× Jump")
        self._disarm()
        self._recompute_reachable(caster)
        self._push_log("buff", actor=caster.name, text=f"{caster.name} uses Step of the Wind ({', '.join(notes)}).")
        return self.to_state()

    # ------------------------------------------------------------------
    # Uncanny Metabolism (L2, p. 51) & Wholeness of Body (L6, p. 52)
    # ------------------------------------------------------------------

    def _resolve_uncanny_metabolism(self: GameSession, caster: Unit) -> GameState:
        if caster.feature_uses.get("uncanny_metabolism", 0) <= 0:
            raise ValueError("Uncanny Metabolism already used (recharges on Long Rest).")
        caster.feature_uses["uncanny_metabolism"] -= 1
        fp_max = focus_point_capacity(caster.class_level)
        caster.feature_uses["focus_points"] = fp_max
        die = martial_arts_die(caster.class_level)
        heal_amt = Dice(self.rng).roll(1, die) + caster.class_level
        healed = 0
        if "healing_blocked" not in caster.conditions:
            before = caster.hp
            caster.hp = min(caster.hp_max, caster.hp + heal_amt)
            healed = caster.hp - before
        self._disarm()
        self._push_log(
            "heal",
            actor=caster.name,
            text=f"{caster.name} triggers Uncanny Metabolism: restored to {fp_max} Focus Points and healed {healed} HP.",
        )
        return self.to_state()

    def _resolve_wholeness_of_body(self: GameSession, caster: Unit) -> GameState:
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        if caster.feature_uses.get("wholeness_of_body", 0) <= 0:
            raise ValueError("No Wholeness of Body uses remaining.")
        caster.bonus_available = False
        caster.feature_uses["wholeness_of_body"] -= 1
        die = martial_arts_die(caster.class_level)
        heal_amt = max(1, Dice(self.rng).roll(1, die) + ability_modifier(caster.wisdom))
        before = caster.hp
        caster.hp = min(caster.hp_max, caster.hp + heal_amt)
        healed = caster.hp - before
        self._disarm()
        self._push_log(
            "heal",
            actor=caster.name,
            text=f"{caster.name} uses Wholeness of Body, regaining {healed} HP ({caster.hp}/{caster.hp_max}).",
        )
        self._monk_fleet_step_trigger(caster)
        self._recompute_reachable(caster)
        return self.to_state()

    # ------------------------------------------------------------------
    # Stunning Strike (L5, p. 51)
    # ------------------------------------------------------------------

    def _monk_offer_stunning_strike(self: GameSession, attacker: Unit, target: Unit) -> None:
        if (
            not is_monk(attacker)
            or attacker.class_level < 5
            or attacker.controller != "player"
            or target.hp <= 0
            or attacker.feature_uses.get("focus_points", 0) < 1
            or "stunning_strike" in attacker.mastery_used
            or self.pending_decision is not None
        ):
            return
        dc = focus_save_dc(attacker)
        self._offer_decision(
            attacker,
            "Stunning Strike",
            f"{attacker.name} hit {target.name}. Spend 1 Focus Point for Stunning Strike (CON DC {dc})?",
            kind="stunning_strike",
            options=[DecisionOption(id="use", label="Use Stunning Strike (1 Focus Point)")],
            data={"target_id": target.id, "dc": dc},
        )

    def _decide_stunning_strike(self: GameSession, attacker: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        target = self.units.get(data["target_id"])
        if target is None or target.hp <= 0 or attacker.feature_uses.get("focus_points", 0) < 1:
            return self.to_state()
        attacker.feature_uses["focus_points"] -= 1
        attacker.mastery_used = [*attacker.mastery_used, "stunning_strike"]
        dc = int(data["dc"])
        dice = Dice(self.rng)
        save = resolve_save(
            dice,
            target=target,
            score=target.constitution,
            dc=dc,
            ability="CON",
            source=attacker,
            units=list(self.units.values()),
            botanical_context=self.botanical_context,
        )
        if not save.success:
            remove_status(target, spell="stunning_strike", source=attacker.id)
            target.status_sources.append({
                "spell": "stunning_strike",
                "source": attacker.id,
                "side": attacker.controller,
                "conditions": ["stunned"],
                "rounds": 1,
                "concentration": False,
                "slot": 0,
            })
            sync_status(target)
            self._push_log("save", actor=attacker.name, text=f"{target.name} fails CON DC {dc} and is Stunned until {attacker.name}'s next turn!")
        else:
            # SRD 5.2 p. 51: on a successful save, target's Speed is halved and next attack against it has Advantage!
            remove_status(target, spell="stunning_strike_grazed", source=attacker.id)
            target.status_sources.append({
                "spell": "stunning_strike_grazed",
                "source": attacker.id,
                "side": attacker.controller,
                "conditions": ["stunning_strike_grazed"],
                "rounds": 1,
                "concentration": False,
                "slot": 0,
            })
            target.guiding_bolt_advantage_sides = max(target.guiding_bolt_advantage_sides, 1)
            sync_status(target)
            self._push_log(
                "save",
                actor=attacker.name,
                text=f"{target.name} saves vs Stunning Strike (CON DC {dc}): Speed halved and next attack against it has Advantage!",
            )
        return self.to_state()

    # ------------------------------------------------------------------
    # Deflect Attacks (L3, p. 51) & Slow Fall (L4, p. 51) & Self-Restoration (L10)
    # ------------------------------------------------------------------

    def _monk_on_attack_damage_reaction(
        self: GameSession,
        victim: Unit,
        attacker: Unit | None,
        amount: int,
        damage_type: str,
        *,
        attack_kind: str = "melee",
    ) -> None:
        """Offer Deflect Attacks Reaction on B/P/S hit (SRD p. 51)."""
        if (
            amount <= 0
            or victim.hp <= 0
            or victim.controller != "player"
            or not is_monk(victim)
            or victim.class_level < 3
            or not victim.reaction_available
            or incapacitated(victim)
            or self.pending_decision is not None
        ):
            return
        from srd.c5_tier4 import has_deflect_energy
        if not has_deflect_energy(victim) and damage_type.lower() not in {"bludgeoning", "piercing", "slashing"}:
            return
        self._offer_decision(
            victim,
            "Deflect Attacks",
            f"{victim.name} took {amount} {damage_type} damage. Spend Reaction to deflect (reduce by 1d10 + DEX + {victim.class_level})?",
            kind="deflect_attacks",
            options=[DecisionOption(id="use", label="Use Deflect Attacks (Reaction)")],
            data={
                "amount": amount,
                "damage_type": damage_type,
                "attacker_id": attacker.id if attacker else "",
                "attack_kind": attack_kind,
            },
        )

    def _decide_deflect_attacks(self: GameSession, victim: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or not victim.reaction_available:
            return self.to_state()
        victim.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(victim, "Reaction")
        dice = Dice(self.rng)
        reduction = max(1, dice.roll(1, 10) + ability_modifier(victim.dexterity) + victim.class_level)
        amount = int(data["amount"])
        restored = min(amount, reduction)
        victim.hp = min(victim.hp_max, victim.hp + restored)
        self._push_log(
            "buff",
            actor=victim.name,
            text=f"{victim.name} uses Deflect Attacks, reducing damage by {restored} (rolled {reduction}).",
        )
        # If reduced to 0 and Focus Point available, offer redirect!
        if reduction >= amount and victim.feature_uses.get("focus_points", 0) >= 1:
            max_sq = 1 if data.get("attack_kind") == "melee" else 12
            targets = [
                u for u in self.units.values()
                if u.id != victim.id and u.controller != victim.controller and u.controller != "scenery"
                and u.hp > 0 and fp_dist(victim, u) <= max_sq
            ]
            if targets:
                dc = focus_save_dc(victim)
                self._offer_decision(
                    victim,
                    "Redirect Deflected Attack",
                    f"Damage reduced to 0! Spend 1 Focus Point to redirect 2d{martial_arts_die(victim.class_level)}+DEX {data['damage_type']} (DEX DC {dc})?",
                    kind="deflect_redirect",
                    options=[
                        DecisionOption(id=t.id, label=f"Redirect at {t.name}")
                        for t in targets[:4]
                    ],
                    data={"damage_type": data["damage_type"], "dc": dc},
                )
        return self.to_state()

    def _decide_deflect_redirect(self: GameSession, victim: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or victim.feature_uses.get("focus_points", 0) < 1:
            return self.to_state()
        target = self.units.get(option.id)
        if target is None or target.hp <= 0:
            return self.to_state()
        victim.feature_uses["focus_points"] -= 1
        dc = int(data["dc"])
        dtype = str(data["damage_type"])
        dice = Dice(self.rng)
        save = resolve_save(
            dice,
            target=target,
            score=target.dexterity,
            dc=dc,
            ability="DEX",
            source=victim,
            units=list(self.units.values()),
            botanical_context=self.botanical_context,
        )
        if not save.success:
            die = martial_arts_die(victim.class_level)
            raw = dice.roll(2, die) + ability_modifier(victim.dexterity)
            dealt = self._hurt(target, max(1, raw), dice, damage_type=dtype, source=victim)
            self._push_log("damage", actor=victim.name, text=f"{victim.name} redirects the attack into {target.name} for {dealt} {dtype} damage!")
        else:
            self._push_log("save", actor=victim.name, text=f"{target.name} dodges {victim.name}'s redirected attack (DEX DC {dc}).")
        return self.to_state()

    def _monk_slow_fall_reduce(self: GameSession, unit: Unit, fall_damage: int) -> int:
        """Apply Monk L4 Slow Fall Reaction automatically/cleanly on fall damage (SRD p. 51)."""
        if fall_damage <= 0 or not is_monk(unit) or unit.class_level < 4:
            return fall_damage
        if not unit.reaction_available or incapacitated(unit):
            return fall_damage
        unit.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(unit, "Reaction")
        reduction = monk_slow_fall_reduction(unit)
        remaining = max(0, fall_damage - reduction)
        self._push_log(
            "buff",
            actor=unit.name,
            text=f"{unit.name} uses Slow Fall (Reaction), reducing fall damage from {fall_damage} to {remaining}.",
        )
        return remaining

    def _monk_end_of_turn(self: GameSession, unit: Unit) -> None:
        """Monk L10 Self-Restoration (p. 52): remove one of Charmed, Frightened, or Poisoned at turn end."""
        if not is_monk(unit) or unit.class_level < 10 or unit.hp <= 0:
            return
        for cond in ("charmed", "frightened", "poisoned"):
            if cond in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != cond]
                for src in list(unit.status_sources):
                    if cond in src.get("conditions", []):
                        src["conditions"] = [c for c in src["conditions"] if c != cond]
                unit.status_sources = [s for s in unit.status_sources if s.get("conditions")]
                sync_status(unit)
                self._push_log(
                    "buff",
                    actor=unit.name,
                    text=f"{unit.name}'s Self-Restoration clears {cond.title()} at the end of their turn.",
                )
                return
