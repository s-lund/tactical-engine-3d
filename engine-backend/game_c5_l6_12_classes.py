"""Level 6–12 class & subclass combat/tactical mixin across all 10 SRD 5.2 classes.

Canonical source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

=============================================================================
INTEGRATOR GLUE MAP (exact call sites for zero-collision integration)
=============================================================================
1. `srd/abilities.py`:
   - Call `install_c5_l6_12_class_abilities(ABILITIES, AbilityDef)` at catalog init.
2. `game.py`:
   - Mix `C5L6To12ClassMixin` into `GameSession` MRO.
   - In `_resolve_ability(...)`: dispatch `self._resolve_c5_l6_12_ability(caster, ability, targets)`
     before the generic fallback (returns `GameState` if handled, else `None`).
   - In `_hurt(...)`:
     - Replace `damage_after_traits(unit, value, kind)` with
       `self._l6_12_damage_after_traits(unit, value, kind)` (Nature's Ward / Elemental Affinity).
     - Record `was_raging = raging(unit)` before reducing HP; after reducing HP to 0 and before
       `damage_at_zero(...)`, call `self._l6_12_on_damage_taken(unit, source, amount, dice,
       hp_before=hp_before, was_raging=was_raging, instant_death=...)` to trigger Abjure Foes break,
       Relentless Rage (L11), and Retaliation (L10).
   - In `_resolve_heal(...)` and `game_c5_spells._resolve_mass_word(...)`:
     - Call `self._l6_12_on_slotted_heal(caster, slot_level=ability.slot_level,
       healed_recipient_ids=[...])` for Cleric L6 Blessed Healer.
   - In Rage activation (`_resolve_rage` / `enter_rage` caller):
     - Call `self._l6_12_on_rage_entered(caster)` for Berserker L6 Mindless Rage and
       Barbarian L7 Instinctive Pounce.
   - In weapon hit resolution (`_resolve_attack` / `_roll_c5_held_weapon`):
     - Before roll: check `consume_brutal_strike_for_attack(...)` (forgoes Reckless Advantage)
       and `self._l6_12_incoming_attack_disadvantage(attacker, defender, is_opportunity_attack=...)`.
     - On hit: call `self._l6_12_on_attack_hit_defender(attacker, defender)` (Multiattack Defense),
       `self._l6_12_weapon_hit_bonuses(...)` (Radiant Strikes, Brutal Strike, Divine Strike,
       Primal Strike), and `effective_mastery_property(attacker)` / `consume_tactical_master(attacker)`.
     - After Hunter's Mark damage: offer/call `self._l6_12_superior_hunters_prey(...)`.
   - In spell damage resolution (`_resolve_spell_attack`, `_resolve_c2_area`, fireball/lightning_bolt):
     - Add `self._l6_12_spell_damage_bonus(caster, ability.id, damage_type, is_cantrip=...)`
       for Empowered Evocation, Elemental Affinity, and Blessed Strikes / Elemental Fury Potent Spellcasting.
     - For Evocation AoEs: call `self._l6_12_sculpt_evocation(...)` and route saves/damage through
       `self._l6_12_resolve_save(...)` + `self._l6_12_save_damage(...)` (also handles Rogue L7 Evasion).
3. `game_initiative.py`:
   - In `_roll_initiative`: OR `self._l6_12_initiative_advantage(unit)` into `advantage` (Feral Instinct).
   - In `_start_individual_turn(unit)`: call `self._l6_12_turn_start(unit)` (Heroic Warrior, Hamstring
     Blow expiry, Abjure Foes turn-choice reset, per-turn strike flags).
   - In `_end_individual_turn(unit)`: call `self._l6_12_turn_end(unit, end_of_turn_cover=...)`
     (Thief L9 Supreme Sneak cover check).
4. `game_c5_actions.py` & `srd/mastery.py` & `combat.py`:
   - Attack action strike cap: use `l6_12_extra_attack_limit(unit, haste_action=...)` (Fighter L11 = 3).
   - `effective_speed(unit)`: include `l6_12_speed_delta_squares(unit)` (Roving +2, Hamstring -3),
     and `roving_has_climb_speed` / `roving_has_swim_speed` in `_movement_context`.
   - `combat.effective_ac(unit)`: add `additional_fighting_style_ac_bonus(unit)` (Champion L7 Defense).
   - `combat.resolve_attack` / `attack_flags`: include `additional_fighting_style_attack_bonus` (Archery)
     and `self._l6_12_incoming_attack_disadvantage` (Escape the Horde / Multiattack Defense).
5. `srd/checks.py`:
   - Apply `apply_reliable_talent_d20(unit, face, skill_or_tool)` inside `resolve_skill_check` (Rogue L7).
=============================================================================
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Any

from combat import facing_toward
from models import GameState, ImpactSpec, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.barbarian import raging
from srd.c5_l6_12_classes import (
    SUPREME_SNEAK_OPTION_ID,
    abjure_foes_action_budget_check,
    abjure_foes_legal_targets,
    abjure_foes_max_targets,
    abjure_foes_reason,
    activate_sorcery_incarnate,
    apply_hamstring_blow,
    apply_heroic_warrior_turn_start,
    apply_l6_12_long_rest,
    apply_l6_12_short_rest,
    apply_mindless_rage_on_rage_start,
    apply_reliable_talent_d20,
    arm_brutal_strike,
    aura_of_protection_bonus,
    blessed_healer_amount,
    blessed_strikes_potent_cantrip_bonus,
    brutal_strike_damage,
    can_retaliate,
    can_trigger_relentless_rage,
    can_trigger_superior_hunters_prey,
    can_use_countercharm,
    can_use_indomitable,
    clear_abjure_foes_on_damage,
    clear_abjure_foes_turn_choice,
    clear_hamstring_blow_from,
    clear_multiattack_defense_turn,
    clear_sculpted_targets,
    consume_brutal_strike_for_attack,
    consume_divine_intervention,
    consume_dual_metamagic,
    consume_natural_recovery_cast,
    consume_tactical_master,
    divine_strike_damage,
    divine_strike_eligible,
    effective_mastery_property,
    elemental_affinity_damage_bonus,
    elemental_fury_potent_cantrip_bonus,
    empowered_evocation_bonus,
    escape_the_horde_disadvantage,
    evasion_damage,
    forceful_blow_followup_path,
    forceful_blow_push_path,
    hunters_mark_damage_die,
    improved_blessed_strikes_temp_hp,
    instinctive_pounce_distance,
    is_sculpted_target,
    l6_12_condition_immune,
    l6_12_damage_resistances,
    l6_12_extra_attack_limit,
    l6_12_initiative_advantage,
    l6_12_speed_delta_squares,
    mark_stealth_attack_pending,
    multiattack_defense_disadvantage,
    primal_strike_damage,
    primal_strike_eligible,
    radiant_strikes_damage,
    ready_dual_metamagic,
    ready_tactical_master,
    record_abjure_foes_turn_choice,
    record_hit_for_multiattack_defense,
    resolve_countercharm_reroll,
    resolve_indomitable_reroll,
    resolve_relentless_rage,
    resolve_stealth_attack_end_of_turn,
    roll_tireless_temp_hp,
    sculpted_save_result,
    set_sculpted_targets,
    spend_heroic_inspiration_reroll,
    superior_hunters_prey_candidates,
    tireless_reason,
    tireless_uses_remaining,
    use_natural_recovery_slots,
)
from srd.checks import CheckResult, ability_for, check_bonus
from srd.dice import Dice
from srd.dying import recover_consciousness
from srd.feature_rules import incapacitated
from srd.mastery import effective_speed
from srd.saves import SaveResult, resolve_save
from srd.status import damage_after_traits, sync_status

if TYPE_CHECKING:
    from game import GameSession


class C5L6To12ClassMixin:
    """Mixin supplying all Level 6–12 class & subclass combat/tactical mechanics."""

    # -----------------------------------------------------------------------
    # Unified ability dispatcher
    # -----------------------------------------------------------------------

    def _resolve_c5_l6_12_ability(
        self: GameSession,
        caster: Unit,
        ability: Any,
        targets: list[Unit],
        **kwargs: Any,
    ) -> GameState | None:
        """Dispatch L6–L12 active class features via the explicit ability registry."""
        from game_ability_dispatch import dispatch_c5_l6_12_ability

        return dispatch_c5_l6_12_ability(self, caster, ability, targets, **kwargs)

    # -----------------------------------------------------------------------
    # Active Class Feature Resolvers
    # -----------------------------------------------------------------------

    def _resolve_abjure_foes(
        self: GameSession,
        caster: Unit,
        ability: Any,
        targets: list[Unit],
    ) -> GameState:
        """Paladin → Level 9: Abjure Foes, rules/SRD_CC_v5.2.pdf p. 55."""
        reason = abjure_foes_reason(caster)
        if reason is not None:
            raise ValueError(reason)
        max_targets = abjure_foes_max_targets(caster)
        legal_by_id = {u.id: u for u in abjure_foes_legal_targets(caster, self.units.values())}
        if not targets or len(targets) > max_targets:
            raise ValueError(f"Choose between 1 and {max_targets} visible hostile creature(s) within 60 feet.")
        if len({t.id for t in targets}) != len(targets):
            raise ValueError("Choose distinct targets for Abjure Foes.")
        if any(t.id not in legal_by_id for t in targets):
            raise ValueError("Every Abjure Foes target must be a visible creature within 60 feet.")

        caster.action_available = False
        caster.feature_uses["channel_divinity"] -= 1
        self._disarm()
        self.show_deployment_zone = False
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} invokes {ability.label} (DC {dc} WIS).",
        )
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        for target in targets:
            save = self._l6_12_resolve_save(
                target,
                score=target.wisdom,
                dc=dc,
                ability="WIS",
                condition="frightened",
                source=caster,
                dice=dice,
            )
            immune = (
                "frightened" in target.condition_immunities
                or l6_12_condition_immune(target, "frightened", self.units.values())
            )
            if not save.success and not immune:
                target.status_sources = [
                    e for e in target.status_sources if e.get("spell") != "abjure_foes"
                ]
                target.status_sources.append({
                    "spell": "abjure_foes",
                    "source": caster.id,
                    "side": caster.controller,
                    "conditions": ["frightened"],
                    "rounds": 10,
                    "dc": dc,
                })
                target.frightened_of = caster.id
                sync_status(target)
                outcome = "hit"
                text = (
                    f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Frightened "
                    f"by Abjure Foes (limited to one of move, action, or Bonus Action)."
                )
            else:
                outcome = "miss"
                text = (
                    f"{target.name} is immune to Frightened."
                    if immune
                    else f"{target.name} succeeds on WIS save ({save.total} vs DC {dc}) against Abjure Foes."
                )
            self._push_log("save", actor=caster.name, target=target.name, text=text)
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome=outcome,
                impact=ImpactSpec(
                    style="buff",
                    asset=ability.icon,
                    origin=origin,
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
        return self.to_state()

    def _resolve_brutal_strike(
        self: GameSession,
        caster: Unit,
        ability: Any,
        *,
        effect: str = "forceful_blow",
    ) -> GameState:
        """Barbarian → Level 9: Brutal Strike, rules/SRD_CC_v5.2.pdf pp. 29–30."""
        choice = arm_brutal_strike(caster, effect, own_turn=self._is_own_turn(caster))
        label = "Forceful Blow" if choice == "forceful_blow" else "Hamstring Blow"
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} readies Brutal Strike ({label}) for the next Strength attack.",
        )
        return self.to_state()

    def _resolve_tactical_master(
        self: GameSession,
        caster: Unit,
        ability: Any,
        *,
        mastery_property: str = "push",
    ) -> GameState:
        """Fighter → Level 9: Tactical Master, rules/SRD_CC_v5.2.pdf p. 48."""
        prop = ready_tactical_master(caster, mastery_property)
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} uses Tactical Master to switch weapon mastery to {prop.title()}.",
        )
        return self.to_state()

    def _resolve_tireless(
        self: GameSession,
        caster: Unit,
        ability: Any,
    ) -> GameState:
        """Ranger → Level 10: Tireless (Temp HP), rules/SRD_CC_v5.2.pdf p. 59."""
        reason = tireless_reason(caster)
        if reason is not None:
            raise ValueError(reason)
        dice = Dice(self.rng)
        gained = roll_tireless_temp_hp(caster, dice)
        caster.action_available = False
        caster.feature_uses["tireless"] = tireless_uses_remaining(caster) - 1
        caster.temp_hp = max(caster.temp_hp, gained)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} uses Tireless and gains {gained} Temporary Hit Points (now {caster.temp_hp}).",
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(style="buff", asset=ability.icon, origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_divine_intervention(
        self: GameSession,
        caster: Unit,
        ability: Any,
        *,
        spell_id: str,
        targets: list[Unit] | None = None,
    ) -> GameState:
        """Cleric → Level 10: Divine Intervention, rules/SRD_CC_v5.2.pdf p. 38.

        Spends Magic action + 1/LR use; grants casting any non-Reaction Cleric spell
        of level <= 5 without a spell slot or Material components.
        """
        grant = consume_divine_intervention(caster, spell_id, dice=Dice(self.rng))
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} calls on Divine Intervention to cast {grant['spell_id']} "
                f"without a spell slot or Material components."
            ),
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster,
            targets[0] if targets else caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(style="buff", asset=ability.icon, origin=pos, target=pos),
        )
        return self.to_state()

    def _resolve_natural_recovery_cast(
        self: GameSession,
        caster: Unit,
        ability: Any,
        *,
        spell_id: str,
    ) -> GameState:
        """Druid → Circle of the Land → Level 6: Natural Recovery free Circle Spell (p. 46)."""
        chosen = consume_natural_recovery_cast(caster, spell_id)
        self._push_log(
            "spell",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} uses Natural Recovery to cast Circle Spell {chosen} without expending a spell slot.",
        )
        return self.to_state()

    def _resolve_natural_recovery_short_rest(
        self: GameSession,
        caster: Unit,
        slot_ranks: Sequence[int],
    ) -> list[int]:
        """Druid L6 Natural Recovery Short Rest slot recovery (<= ceil(level/2), max L5)."""
        recovered = use_natural_recovery_slots(caster, slot_ranks)
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name="Natural Recovery",
            text=f"{caster.name} recovers spell slots {recovered} via Natural Recovery.",
        )
        return recovered

    def _resolve_sorcery_incarnate(
        self: GameSession,
        caster: Unit,
        ability: Any,
    ) -> GameState:
        """Sorcerer → Level 7: Sorcery Incarnate, rules/SRD_CC_v5.2.pdf p. 66."""
        activate_sorcery_incarnate(caster)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} spends 2 Sorcery Points via Sorcery Incarnate to activate "
                f"Innate Sorcery (up to 2 Metamagic options per spell)."
            ),
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(style="buff", asset=ability.icon, origin=pos, target=pos),
        )
        return self.to_state()

    def _ready_sorcery_incarnate_metamagic(
        self: GameSession,
        caster: Unit,
        options: Sequence[str],
    ) -> tuple[str, ...]:
        """Ready 1 or 2 Metamagic options (2 allowed while Sorcery Incarnate Innate Sorcery active)."""
        return ready_dual_metamagic(caster, options)

    def _spend_sorcery_incarnate_metamagic(self: GameSession, caster: Unit) -> tuple[str, ...]:
        """Spend Sorcery Points for all readied Metamagic options on cast."""
        return consume_dual_metamagic(caster)

    # -----------------------------------------------------------------------
    # Saving Throw, Condition Immunity, Sculpt Spells & Evasion Hooks
    # -----------------------------------------------------------------------

    def _l6_12_sculpt_evocation(
        self: GameSession,
        caster: Unit,
        spell_id: str,
        spell_level: int,
        chosen_ids: Sequence[str],
        candidates: Iterable[Unit],
    ) -> list[str]:
        """Wizard → Evoker → Level 6: Sculpt Spells (p. 82)."""
        protected = set_sculpted_targets(
            caster, spell_id, spell_level, chosen_ids, candidates, self.units.values()
        )
        if protected:
            names = [self.units[uid].name for uid in protected if uid in self.units]
            self._push_log(
                "buff",
                actor=caster.name,
                attack_name="Sculpt Spells",
                text=f"{caster.name} sculpts {spell_id} around {', '.join(names)}.",
            )
        return protected

    def _l6_12_clear_sculpted(self: GameSession, caster: Unit) -> None:
        clear_sculpted_targets(caster)

    def _l6_12_resolve_save(
        self: GameSession,
        target: Unit,
        *,
        score: int,
        dc: int,
        ability: str,
        extra: int = 0,
        advantage: bool = False,
        disadvantage: bool = False,
        condition: str | None = None,
        source: Unit | None = None,
        dice: Dice | None = None,
        auto_indomitable: bool = False,
        auto_countercharm: bool = False,
    ) -> SaveResult:
        """Resolve a saving throw with all L6–L12 passive & reaction/reroll hooks.

        Covers:
        - Evoker L6 Sculpt Spells (auto-success)
        - Berserker L6 Mindless Rage / Devotion L7 Aura of Devotion / Paladin L10 Aura of Courage /
          Land Druid L10 Nature's Ward (condition immunity)
        - Paladin L6 Aura of Protection (+max(1, CHA mod) non-stacking within 10 ft)
        - Bard L7 Countercharm (Reaction reroll with Advantage within 30 ft for Charmed/Frightened)
        - Fighter L9 Indomitable (1/LR reroll failed save with +Fighter level bonus)
        """
        roll_dice = dice or Dice(self.rng)
        units = list(self.units.values())

        if is_sculpted_target(source, target):
            return sculpted_save_result(dc, ability)

        if condition and l6_12_condition_immune(target, condition, units):
            return SaveResult(
                d20=0,
                d20_other=None,
                modifier=0,
                extra=0,
                total=dc,
                dc=dc,
                success=True,
                ability=ability,
                advantage=False,
                disadvantage=False,
            )

        aura_bonus = aura_of_protection_bonus(target, units)
        result = resolve_save(
            roll_dice,
            score=score,
            dc=dc,
            ability=ability,
            extra=extra + aura_bonus,
            advantage=advantage,
            disadvantage=disadvantage,
            target=target,
            condition=condition,
            source=source,
            units=units,
        )

        # Bard L7 Countercharm (Reaction reroll with Advantage for Charmed/Frightened within 30 ft).
        if not result.success and auto_countercharm and condition in {"charmed", "frightened"}:
            result = self._l6_12_try_countercharm(target, result, condition=condition, dice=roll_dice)

        # Fighter L9 Indomitable (1/LR reroll failed save + Fighter level).
        if not result.success and auto_indomitable and can_use_indomitable(target, result):
            result = self._l6_12_use_indomitable(target, result, dice=roll_dice)

        return result

    def _l6_12_use_indomitable(
        self: GameSession,
        unit: Unit,
        save_result: SaveResult,
        *,
        dice: Dice | None = None,
    ) -> SaveResult:
        """Fighter → Level 9: Indomitable reroll (+Fighter level, must use new roll)."""
        roll_dice = dice or Dice(self.rng)
        rerolled = resolve_indomitable_reroll(unit, save_result, roll_dice)
        outcome = "succeeds" if rerolled.success else "fails"
        self._push_log(
            "save",
            actor=unit.name,
            attack_name="Indomitable",
            text=(
                f"{unit.name} uses Indomitable (+{unit.class_level}): rerolls d20={rerolled.d20} "
                f"for {rerolled.total} vs DC {rerolled.dc} and {outcome}."
            ),
        )
        return rerolled

    def _l6_12_try_countercharm(
        self: GameSession,
        target: Unit,
        save_result: SaveResult,
        *,
        condition: str | None,
        dice: Dice | None = None,
        bard: Unit | None = None,
    ) -> SaveResult:
        """Bard → Level 7: Countercharm (Reaction reroll with Advantage within 30 ft)."""
        roll_dice = dice or Dice(self.rng)
        candidates = (
            [bard]
            if bard is not None
            else [
                u
                for u in self.units.values()
                if u.controller == target.controller
                and can_use_countercharm(u, target, save_result=save_result, condition=condition)
            ]
        )
        for actor in candidates:
            if actor is not None and can_use_countercharm(
                actor, target, save_result=save_result, condition=condition
            ):
                rerolled = resolve_countercharm_reroll(
                    actor, target, save_result, condition=condition, dice=roll_dice
                )
                self._end_merge_with_shadows(actor, reason="taking a Reaction")
                outcome = "succeeds" if rerolled.success else "fails"
                self._push_log(
                    "save",
                    actor=actor.name,
                    target=target.name,
                    attack_name="Countercharm",
                    text=(
                        f"{actor.name} uses Countercharm (Reaction): {target.name} rerolls with "
                        f"Advantage ({rerolled.d20}/{rerolled.d20_other}) for {rerolled.total} "
                        f"vs DC {rerolled.dc} and {outcome}."
                    ),
                )
                return rerolled
        return save_result

    def _l6_12_save_damage(
        self: GameSession,
        target: Unit,
        raw_damage: int,
        *,
        save_ability: str,
        save_succeeded: bool,
        half_on_save: bool = True,
        caster: Unit | None = None,
    ) -> int:
        """Apply Sculpt Spells (0 on half-damage save) and Rogue L7 Evasion (0 pass / half fail)."""
        if is_sculpted_target(caster, target) and half_on_save:
            return 0
        return evasion_damage(
            target,
            raw_damage,
            save_ability=save_ability,
            save_succeeded=save_succeeded,
            half_on_save=half_on_save,
        )

    # -----------------------------------------------------------------------
    # Skill / Tool Checks (Rogue L7 Reliable Talent) & Heroic Inspiration
    # -----------------------------------------------------------------------

    def _l6_12_resolve_skill_check(
        self: GameSession,
        unit: Unit,
        skill_or_tool: str,
        *,
        dc: int | None = None,
        dice: Dice | None = None,
        advantage: bool = False,
        disadvantage: bool = False,
        extra_bonus: int = 0,
    ) -> CheckResult:
        """Resolve a skill/tool check honoring Rogue L7 Reliable Talent (d20 <= 9 -> 10)."""
        ability_for(skill_or_tool)  # validate skill or tool name
        roll_dice = dice or Dice(self.rng)
        eff_adv = advantage and not disadvantage
        eff_dis = disadvantage and not advantage
        d20_low: int | None = None
        if eff_adv or eff_dis:
            a, b = roll_dice.d20(), roll_dice.d20()
            raw_d20 = max(a, b) if eff_adv else min(a, b)
            d20_low = min(a, b) if eff_adv else max(a, b)
        else:
            raw_d20 = roll_dice.d20()
        d20 = apply_reliable_talent_d20(unit, raw_d20, skill_or_tool)
        mod = check_bonus(unit, skill_or_tool)
        total = d20 + mod + extra_bonus
        return CheckResult(
            d20=d20,
            d20_low=d20_low,
            modifier=mod,
            total=total,
            dc=dc,
            opposed_total=None,
            success=(dc is None) or (total >= dc),
            disadvantage=eff_dis,
            advantage=eff_adv,
            extra_bonus=extra_bonus,
            skill=skill_or_tool,
        )

    def _l6_12_spend_heroic_inspiration(
        self: GameSession,
        unit: Unit,
        die_sides: int = 20,
        *,
        dice: Dice | None = None,
    ) -> int:
        """Champion L10 Heroic Warrior / Rules Glossary Heroic Inspiration die reroll."""
        roll_dice = dice or Dice(self.rng)
        new_roll = spend_heroic_inspiration_reroll(unit, die_sides, roll_dice)
        self._push_log(
            "check",
            actor=unit.name,
            attack_name="Heroic Inspiration",
            text=f"{unit.name} expends Heroic Inspiration to reroll d{die_sides}: {new_roll}.",
        )
        return new_roll

    # -----------------------------------------------------------------------
    # Attack, Weapon Damage, Spell Damage, and Superior Hunter's Prey Hooks
    # -----------------------------------------------------------------------

    def _l6_12_prepare_attack_modifiers(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        *,
        own_turn: bool,
        has_disadvantage: bool,
        is_opportunity_attack: bool = False,
        strength_attack: bool | None = None,
    ) -> dict[str, Any]:
        """Compute L6–L12 pre-roll attack adjustments (Brutal Strike, Defensive Tactics, Tactical Master)."""
        def_disadv = self._l6_12_incoming_attack_disadvantage(
            attacker, defender, is_opportunity_attack=is_opportunity_attack
        )
        effective_disadv = has_disadvantage or def_disadv
        brutal_effect = consume_brutal_strike_for_attack(
            attacker,
            own_turn=own_turn,
            has_disadvantage=effective_disadv,
            strength_attack=strength_attack,
        )
        mastery_prop = effective_mastery_property(attacker)
        tactical_used = consume_tactical_master(attacker)
        return {
            "defensive_tactics_disadvantage": def_disadv,
            "brutal_strike_effect": brutal_effect,
            "forgo_advantage": brutal_effect is not None,
            "mastery_property": mastery_prop,
            "tactical_master_override": tactical_used,
        }

    def _l6_12_incoming_attack_disadvantage(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        *,
        is_opportunity_attack: bool = False,
    ) -> bool:
        """Hunter Ranger L7 Defensive Tactics: Escape the Horde (OA) or Multiattack Defense."""
        return escape_the_horde_disadvantage(
            defender, is_opportunity_attack=is_opportunity_attack
        ) or multiattack_defense_disadvantage(attacker, defender)

    def _l6_12_on_attack_hit_defender(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
    ) -> None:
        """Record hit on defender for Hunter L7 Multiattack Defense."""
        record_hit_for_multiattack_defense(defender, attacker.id)

    def _l6_12_weapon_hit_bonuses(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        dice: Dice,
        *,
        attack_kind: str | None = None,
        weapon_damage_type: str = "",
        critical: bool = False,
        own_turn: bool = True,
        is_weapon_attack: bool = True,
        is_beast_attack: bool = False,
        divine_strike_type: str = "radiant",
        primal_strike_type: str = "fire",
        brutal_effect: str | None = None,
        follow_forceful_blow: bool = True,
    ) -> list[tuple[int, str, str]]:
        """Compute L6–L12 bonus weapon/beast hit damage & riders.

        Covers:
        - Paladin L11 Radiant Strikes (+1d8 Radiant on every Melee weapon/Unarmed hit)
        - Barbarian L9 Brutal Strike (+1d10 weapon type + Forceful Blow / Hamstring Blow)
        - Cleric L7 Blessed Strikes: Divine Strike (+1d8 Necrotic/Radiant 1/turn weapon hit)
        - Druid L7 Elemental Fury: Primal Strike (+1d8 Cold/Fire/Lightning/Thunder 1/turn weapon/Wild Shape hit)

        Returns list of `(amount, damage_type, feature_label)`.
        """
        bonuses: list[tuple[int, str, str]] = []
        kind = attack_kind or attacker.attack_kind

        # Paladin L11 Radiant Strikes (every Melee weapon / Unarmed hit).
        rad_dmg, rad_type = radiant_strikes_damage(
            attacker, dice, attack_kind=kind, critical=critical
        )
        if rad_dmg > 0:
            bonuses.append((rad_dmg, rad_type, "Radiant Strikes"))

        # Cleric L7 Blessed Strikes: Divine Strike (1/turn weapon hit).
        if divine_strike_eligible(
            attacker,
            own_turn=own_turn,
            is_weapon_attack=is_weapon_attack,
            used_this_turn=bool(attacker.feature_uses.get("divine_strike_used", 0)),
        ):
            ds_dmg, ds_type = divine_strike_damage(
                attacker, dice, damage_type=divine_strike_type, critical=critical
            )
            attacker.feature_uses["divine_strike_used"] = 1
            bonuses.append((ds_dmg, ds_type, "Divine Strike"))

        # Druid L7 Elemental Fury: Primal Strike (1/turn weapon or Wild Shape beast hit).
        if primal_strike_eligible(
            attacker,
            own_turn=own_turn,
            is_weapon_or_beast_attack=is_weapon_attack or is_beast_attack,
            used_this_turn=bool(attacker.feature_uses.get("primal_strike_used", 0)),
        ):
            ps_dmg, ps_type = primal_strike_damage(
                attacker, dice, damage_type=primal_strike_type, critical=critical
            )
            attacker.feature_uses["primal_strike_used"] = 1
            bonuses.append((ps_dmg, ps_type, "Primal Strike"))

        # Barbarian L9/L13/L17 Brutal Strike (+1d10 or +2d10 weapon type + 1 or 2 riders).
        if brutal_effect:
            effects = [p.strip() for p in str(brutal_effect).split("+") if p.strip()]
            valid_effects = [e for e in effects if e in {"forceful_blow", "hamstring_blow", "staggering_blow", "sundering_blow"}]
            if valid_effects:
                b_dmg = brutal_strike_damage(attacker, dice, critical=critical)
                b_type = (weapon_damage_type or attacker.damage_type or "slashing").lower()
                bonuses.append((b_dmg, b_type, f"Brutal Strike ({'+'.join(valid_effects)})"))
                from srd.c5_tier4 import update_tier4_meta
                for eff in valid_effects:
                    if eff == "hamstring_blow":
                        apply_hamstring_blow(attacker, defender)
                        self._push_log(
                            "buff",
                            actor=attacker.name,
                            target=defender.name,
                            attack_name="Hamstring Blow",
                            text=f"{defender.name}'s Speed is reduced by 15 feet until the start of {attacker.name}'s next turn.",
                        )
                    elif eff == "forceful_blow":
                        self._apply_forceful_blow_movement(
                            attacker, defender, follow_up=follow_forceful_blow
                        )
                    elif eff == "staggering_blow":
                        update_tier4_meta(defender, staggering_blow={"source": attacker.id})
                        defender.status_sources.append({
                            "spell": "staggering_blow", "source": attacker.id, "side": attacker.controller,
                            "conditions": ["no_reactions"], "rounds": 1,
                        })
                        sync_status(defender)
                        self._push_log(
                            "buff", actor=attacker.name, target=defender.name, attack_name="Staggering Blow",
                            text=f"Staggering Blow: {defender.name} has Disadvantage on its next saving throw and cannot make Opportunity Attacks.",
                        )
                    elif eff == "sundering_blow":
                        update_tier4_meta(defender, sundering_blow={"source": attacker.id})
                        self._push_log(
                            "buff", actor=attacker.name, target=defender.name, attack_name="Sundering Blow",
                            text=f"Sundering Blow: the next ally attack roll against {defender.name} gains +5!",
                        )

        return bonuses

    def _apply_forceful_blow_movement(
        self: GameSession,
        attacker: Unit,
        defender: Unit,
        *,
        follow_up: bool = True,
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Push target up to 15 ft straight away, then optionally advance half Speed (no OA)."""
        occupied = self._occupied()
        push_path = forceful_blow_push_path(
            attacker, defender, self.grid, occupied, self.void_tiles
        )
        pushed_dest = push_path[-1]
        if pushed_dest != (defender.position.x, defender.position.y):
            defender.position.x, defender.position.y = pushed_dest
            self._push_log(
                "buff",
                actor=attacker.name,
                target=defender.name,
                attack_name="Forceful Blow",
                text=f"{defender.name} is pushed {5 * (len(push_path) - 1)} feet away to {pushed_dest}.",
            )
        attacker_dest = (attacker.position.x, attacker.position.y)
        if follow_up and not incapacitated(attacker):
            speed = self._l6_12_effective_speed(attacker)
            follow_path = forceful_blow_followup_path(
                attacker, pushed_dest, speed, self.grid, self._occupied(), self.void_tiles
            )
            attacker_dest = follow_path[-1]
            if attacker_dest != (attacker.position.x, attacker.position.y):
                attacker.position.x, attacker.position.y = attacker_dest
                attacker.facing = facing_toward(attacker_dest, pushed_dest)
                self._push_log(
                    "buff",
                    actor=attacker.name,
                    attack_name="Forceful Blow",
                    text=(
                        f"{attacker.name} advances {5 * (len(follow_path) - 1)} feet toward "
                        f"{defender.name} without provoking Opportunity Attacks."
                    ),
                )
        return pushed_dest, attacker_dest

    def _l6_12_spell_damage_bonus(
        self: GameSession,
        caster: Unit,
        spell_id: str,
        damage_type: str,
        *,
        is_cantrip: bool = False,
        already_applied_empowered: bool = False,
        already_applied_affinity: bool = False,
    ) -> int:
        """Compute L6–L12 bonus spell damage (Empowered Evocation, Elemental Affinity, Potent Spellcasting)."""
        bonus = 0
        bonus += empowered_evocation_bonus(
            caster, spell_id, already_applied_this_cast=already_applied_empowered
        )
        bonus += elemental_affinity_damage_bonus(
            caster,
            damage_type,
            is_spell=True,
            already_applied_this_cast=already_applied_affinity,
        )
        if is_cantrip:
            bonus += blessed_strikes_potent_cantrip_bonus(caster, spell_id)
            bonus += elemental_fury_potent_cantrip_bonus(caster, spell_id)
        return bonus

    def _l6_12_apply_improved_blessed_strikes_temp_hp(
        self: GameSession,
        caster: Unit,
        spell_id: str,
        damage_dealt: int,
    ) -> Unit | None:
        """Cleric → Level 14: Improved Blessed Strikes — Potent Spellcasting (SRD 5.2 p. 38).

        When a Cleric cantrip deals damage to a creature, grant 2 × WIS modifier
        Temporary Hit Points to yourself or another creature within 60 feet.
        """
        if damage_dealt <= 0:
            return None
        thp = improved_blessed_strikes_temp_hp(caster, spell_id)
        if thp <= 0:
            return None
        from models import DecisionOption
        from srd.grapple import distance as _fp_dist

        allies = [
            u for u in self.units.values()
            if u.controller == caster.controller
            and u.hp > 0
            and not u.dead
            and _fp_dist(caster, u) <= 12
        ]
        if not allies:
            allies = [caster] if caster.hp > 0 and not caster.dead else []
        benefiting = [u for u in allies if u.temp_hp < thp]
        if not benefiting:
            return None
        if (
            caster.controller == "player"
            and len(benefiting) > 1
            and self.pending_decision is None
        ):
            benefiting.sort(key=lambda u: (0 if u.id == caster.id else 1, u.hp - u.hp_max, u.name))
            self._offer_decision(
                caster,
                "Improved Blessed Strikes",
                f"Your Cleric cantrip dealt damage! Grant {thp} Temporary Hit Points to yourself or an ally within 60 feet:",
                kind="improved_blessed_strikes",
                options=[
                    DecisionOption(
                        id=u.id,
                        label=f"{u.name} (HP {u.hp}/{u.hp_max}, Temp {u.temp_hp})",
                        target_id=u.id,
                    )
                    for u in benefiting
                ],
                data={"temp_hp": thp},
            )
            return None
        recipient = min(benefiting, key=lambda u: (u.temp_hp, u.hp - u.hp_max, u.id != caster.id))
        recipient.temp_hp = max(recipient.temp_hp, thp)
        self._push_log(
            "buff",
            actor=caster.name,
            target=recipient.name,
            attack_name="Improved Blessed Strikes",
            text=f"Improved Blessed Strikes grants {recipient.name} {thp} Temporary Hit Points.",
        )
        return recipient

    def _decide_improved_blessed_strikes(
        self: GameSession,
        caster: Unit,
        option: Any,
        data: dict[str, Any],
        action: Any,
    ) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        thp = int(data.get("temp_hp", 0))
        target = self.units.get(option.target_id or option.id)
        if target is not None and target.hp > 0 and not target.dead and thp > target.temp_hp:
            target.temp_hp = thp
            self._push_log(
                "buff",
                actor=caster.name,
                target=target.name,
                attack_name="Improved Blessed Strikes",
                text=f"Improved Blessed Strikes grants {target.name} {thp} Temporary Hit Points.",
            )
        return self.to_state()

    def _l6_12_superior_hunters_prey(
        self: GameSession,
        ranger: Unit,
        primary_target: Unit,
        secondary_target: Unit,
        dice: Dice,
        *,
        extra_damage: int | None = None,
    ) -> int:
        """Ranger → Hunter → Level 11: Superior Hunter's Prey, rules/SRD_CC_v5.2.pdf p. 61.

        Once per turn when dealing damage to a Hunter's Mark target, deal the mark's
        extra Force damage (1d6, or 1d10 at L20) to a second visible creature within 30 ft.
        """
        used = bool(ranger.feature_uses.get("superior_hunters_prey_used", 0))
        if not can_trigger_superior_hunters_prey(ranger, primary_target, used_this_turn=used):
            raise ValueError("Superior Hunter's Prey is not available for this attack.")
        candidates = superior_hunters_prey_candidates(ranger, primary_target, self.units.values())
        if secondary_target.id not in {u.id for u in candidates}:
            raise ValueError("Secondary target must be a different visible creature within 30 feet of the marked creature.")
        amount = (
            int(extra_damage)
            if extra_damage is not None
            else dice.roll(1, hunters_mark_damage_die(ranger))
        )
        ranger.feature_uses["superior_hunters_prey_used"] = 1
        dealt = self._l6_12_apply_damage_with_traits(
            secondary_target, amount, "force", dice, source=ranger, spell="superior_hunters_prey"
        )
        self._push_log(
            "damage",
            actor=ranger.name,
            target=secondary_target.name,
            attack_name="Superior Hunter's Prey",
            damage=dealt,
            text=f"Superior Hunter's Prey deals {dealt} Force damage to {secondary_target.name}.",
        )
        return dealt

    # -----------------------------------------------------------------------
    # Defense, Damage Traits, Relentless Rage & Retaliation Hooks
    # -----------------------------------------------------------------------

    def _l6_12_damage_after_traits(
        self: GameSession,
        unit: Unit,
        amount: int,
        damage_type: str,
        *,
        source: Unit | None = None,
    ) -> int:
        """Apply base `damage_after_traits` plus Nature's Ward, Elemental Affinity, Tier-4 defenses & Irresistible Offense."""
        from srd.c5_tier4 import tier4_damage_resistances
        kind = damage_type.lower()
        extra_res = bool(
            kind
            and (
                kind in l6_12_damage_resistances(unit)
                or tier4_damage_resistances(unit, kind, self.units.values(), session=self)
            )
        )
        return damage_after_traits(
            unit, amount, damage_type, source=source, extra_resistant=extra_res
        )

    def _l6_12_apply_damage_with_traits(
        self: GameSession,
        target: Unit,
        amount: int,
        damage_type: str,
        dice: Dice,
        *,
        source: Unit | None = None,
        spell: str | None = None,
    ) -> int:
        """Apply damage through L6–L12 resistances + `_hurt`."""
        adjusted = self._l6_12_damage_after_traits(target, amount, damage_type, source=source)
        if adjusted != damage_after_traits(target, amount, damage_type, source=source):
            # Pass untyped adjusted damage so `_hurt` does not halve a second time.
            return self._hurt(target, adjusted, dice, damage_type="", source=source, spell=spell)
        return self._hurt(target, amount, dice, damage_type=damage_type, source=source, spell=spell)

    def _l6_12_on_damage_taken(
        self: GameSession,
        defender: Unit,
        attacker: Unit | None,
        amount: int,
        dice: Dice,
        *,
        hp_before: int,
        was_raging: bool = False,
        instant_death: bool = False,
        auto_retaliation: bool = False,
    ) -> dict[str, Any]:
        """Post-damage triggers: Abjure Foes break, Relentless Rage (L11), Retaliation (L10)."""
        info: dict[str, Any] = {
            "abjure_foes_ended": False,
            "relentless_rage_saved": False,
            "relentless_rage_save": None,
            "retaliation_available": False,
            "retaliation_result": None,
        }

        if amount > 0 and clear_abjure_foes_on_damage(defender, amount):
            info["abjure_foes_ended"] = True
            self._push_log(
                "buff",
                actor=defender.name,
                text=f"{defender.name} takes damage and is no longer Frightened by Abjure Foes.",
            )

        # Barbarian L11 Relentless Rage: drop to 0 HP while Raging (not instant death).
        if can_trigger_relentless_rage(
            defender, was_raging=was_raging, instant_death=instant_death
        ):
            saved, save_res, new_hp = resolve_relentless_rage(
                defender,
                dice,
                was_raging=was_raging,
                instant_death=instant_death,
                units=self.units.values(),
            )
            info["relentless_rage_saved"] = saved
            info["relentless_rage_save"] = save_res
            if saved:
                self._push_log(
                    "save",
                    actor=defender.name,
                    attack_name="Relentless Rage",
                    text=(
                        f"{defender.name} succeeds on DC {save_res.dc} Relentless Rage CON save "
                        f"({save_res.total}) and stays standing at {new_hp} HP!"
                    ),
                )
            else:
                self._push_log(
                    "save",
                    actor=defender.name,
                    attack_name="Relentless Rage",
                    text=f"{defender.name} fails DC {save_res.dc} Relentless Rage CON save ({save_res.total}).",
                )

        # Berserker L10 Retaliation: Reaction melee attack when damaged within 5 ft.
        if can_retaliate(defender, attacker, damage_taken=amount):
            info["retaliation_available"] = True
            if auto_retaliation and attacker is not None:
                info["retaliation_result"] = self._l6_12_execute_retaliation(
                    defender, attacker, dice
                )

        return info

    def _l6_12_execute_retaliation(
        self: GameSession,
        defender: Unit,
        attacker: Unit,
        dice: Dice,
    ) -> dict[str, Any]:
        """Berserker L10 Retaliation: spend Reaction to make one melee attack within 5 ft (p. 30)."""
        if not can_retaliate(defender, attacker, damage_taken=1):
            raise ValueError("Retaliation cannot be used against this attacker.")
        from combat import effective_ac
        from srd.attack import resolve_attack

        defender.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(defender, "Reaction")
        defender.facing = facing_toward(
            (defender.position.x, defender.position.y),
            (attacker.position.x, attacker.position.y),
        )
        result = resolve_attack(
            dice,
            attack_bonus=defender.attack_bonus,
            target_ac=effective_ac(attacker),
            damage_dice=defender.damage_dice,
            damage_die=defender.damage_die,
            damage_modifier=defender.damage_modifier,
            advantage=False,
            disadvantage=False,
        )
        dealt = 0
        if result.outcome == "hit":
            dealt = self._l6_12_apply_damage_with_traits(
                attacker,
                result.damage,
                defender.damage_type or "slashing",
                dice,
                source=defender,
            )
            self._push_log(
                "attack",
                actor=defender.name,
                target=attacker.name,
                attack_name="Retaliation",
                damage=dealt,
                text=(
                    f"{defender.name} retaliates (Reaction) against {attacker.name} "
                    f"({result.d20_total} vs AC {result.target_ac}) for {dealt} damage!"
                ),
            )
        else:
            self._push_log(
                "attack",
                actor=defender.name,
                target=attacker.name,
                attack_name="Retaliation",
                text=(
                    f"{defender.name} retaliates (Reaction) against {attacker.name} "
                    f"({result.d20_total} vs AC {result.target_ac}) and misses."
                ),
            )
        return {"result": result, "damage": dealt}

    # -----------------------------------------------------------------------
    # Healing, Rage Entry, Speed, Turn Lifecycle & Rest Hooks
    # -----------------------------------------------------------------------

    def _l6_12_on_slotted_heal(
        self: GameSession,
        caster: Unit,
        *,
        slot_level: int,
        healed_recipient_ids: Iterable[str],
    ) -> int:
        """Cleric → Life Domain → Level 6: Blessed Healer, rules/SRD_CC_v5.2.pdf p. 40."""
        bonus = blessed_healer_amount(
            caster, slot_level=slot_level, healed_recipient_ids=healed_recipient_ids
        )
        if bonus <= 0:
            return 0
        cap = max(0, caster.hp_max - max(0, caster.hp))
        healed = min(bonus, cap)
        if healed <= 0:
            return 0
        was_down = caster.hp <= 0
        caster.hp = min(caster.hp_max, max(0, caster.hp) + healed)
        if was_down and caster.hp > 0:
            recover_consciousness(caster)
        self._push_log(
            "heal",
            actor=caster.name,
            target=caster.name,
            attack_name="Blessed Healer",
            heal=healed,
            text=f"Blessed Healer restores {healed} Hit Points to {caster.name}.",
        )
        return healed

    def _l6_12_on_rage_entered(
        self: GameSession,
        unit: Unit,
        *,
        pounce_dest: tuple[int, int] | None = None,
    ) -> dict[str, Any]:
        """Barbarian Rage entry hooks: Berserker L6 Mindless Rage + Barbarian L7 Instinctive Pounce."""
        ended = apply_mindless_rage_on_rage_start(unit)
        if ended:
            self._push_log(
                "buff",
                actor=unit.name,
                attack_name="Mindless Rage",
                text=f"Mindless Rage ends {', '.join(ended)} on {unit.name}.",
            )
        pounce_budget = instinctive_pounce_distance(unit, self._l6_12_effective_speed(unit))
        moved_to: tuple[int, int] | None = None
        if pounce_dest is not None and pounce_budget > 0:
            from pathfinding import dijkstra_reachable

            grid, blocked, no_stand, hard = self._movement_context(unit)
            paths = dijkstra_reachable(
                grid,
                (unit.position.x, unit.position.y),
                pounce_budget,
                blocked,
                no_stand=no_stand,
                difficult=hard,
            )
            if pounce_dest not in paths:
                raise ValueError("Instinctive Pounce destination exceeds half your Speed or is blocked.")
            unit.position.x, unit.position.y = pounce_dest
            moved_to = pounce_dest
            self._push_log(
                "buff",
                actor=unit.name,
                attack_name="Instinctive Pounce",
                text=f"{unit.name} uses Instinctive Pounce to move to {pounce_dest}.",
            )
        return {
            "mindless_rage_ended": ended,
            "instinctive_pounce_squares": pounce_budget,
            "pounced_to": moved_to,
        }

    def _l6_12_effective_speed(self: GameSession, unit: Unit) -> float:
        """Effective Speed in 5-ft squares honoring Roving (+2) and Hamstring Blow (-3)."""
        return effective_speed(unit)

    def _l6_12_attack_action_capacity(
        self: GameSession,
        unit: Unit,
        *,
        haste_action: bool = False,
    ) -> int:
        """Own-turn Attack action strike count (Fighter L11 Two Extra Attacks = 3)."""
        return l6_12_extra_attack_limit(unit, haste_action=haste_action)

    def _l6_12_initiative_advantage(self: GameSession, unit: Unit) -> bool:
        """Barbarian L7 Feral Instinct Initiative Advantage."""
        return l6_12_initiative_advantage(unit)

    def _l6_12_check_abjure_foes_budget(self: GameSession, unit: Unit, kind: str) -> None:
        """Validate & record an abjured creature's single move/action/bonus choice this turn."""
        err = abjure_foes_action_budget_check(unit, kind)
        if err is not None:
            raise ValueError(err)
        record_abjure_foes_turn_choice(unit, kind)

    def _l6_12_mark_stealth_attack(self: GameSession, rogue: Unit) -> None:
        """Thief L9 Supreme Sneak: flag Hide Invisible to persist if ending turn behind 3/4 or Total Cover."""
        mark_stealth_attack_pending(rogue)

    def _l6_12_turn_start(self: GameSession, unit: Unit) -> None:
        """Start-of-turn lifecycle hooks for all L6–L12 class features."""
        # Champion L10 Heroic Warrior: gain Heroic Inspiration at combat turn start if lacking.
        if apply_heroic_warrior_turn_start(unit, in_combat=bool(self.initiative_order)):
            self._push_log(
                "buff",
                actor=unit.name,
                attack_name="Heroic Warrior",
                text=f"{unit.name} gains Heroic Inspiration from Heroic Warrior.",
            )
        # Clear once-per-turn flags & readied attack modifiers.
        for key in (
            "brutal_strike_used",
            "divine_strike_used",
            "primal_strike_used",
            "superior_hunters_prey_used",
        ):
            unit.feature_uses.pop(key, None)
        clear_hamstring_blow_from(unit.id, self.units.values())
        clear_abjure_foes_turn_choice(unit)
        clear_multiattack_defense_turn(self.units.values())
        clear_sculpted_targets(unit)
        if hasattr(self, "_tier4_turn_start"):
            self._tier4_turn_start(unit)

    def _l6_12_turn_end(
        self: GameSession,
        unit: Unit,
        *,
        end_of_turn_cover: str = "none",
    ) -> bool:
        """End-of-turn lifecycle hooks (Thief L9 Supreme Sneak cover check, Multiattack Defense, Tier 4)."""
        clear_multiattack_defense_turn(self.units.values())
        if hasattr(self, "_tier4_turn_end"):
            self._tier4_turn_end(unit)
        return resolve_stealth_attack_end_of_turn(unit, end_of_turn_cover=end_of_turn_cover)

    def _l6_12_apply_short_rest(self: GameSession, unit: Unit) -> None:
        apply_l6_12_short_rest(unit)

    def _l6_12_apply_long_rest(self: GameSession, unit: Unit) -> None:
        apply_l6_12_long_rest(unit)
