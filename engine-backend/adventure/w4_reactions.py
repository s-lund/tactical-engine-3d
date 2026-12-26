"""W4 Authored NPC / Guard Reactions, Exploration Subtle Spell, and Opt-in Metadata Mechanics.

Canonical rules:
- Spell Descriptions → Disguise Self (p. 124), Alter Self (p. 107), rules/SRD_CC_v5.2.pdf
- Classes → Sorcerer → Subtle Spell (p. 67), Spellcasting → Components (pp. 105–106), rules/SRD_CC_v5.2.pdf
- Playing the Game → Ability Checks / Advantage & Disadvantage (p. 12), rules/SRD_CC_v5.2.pdf
- Attribution: NOTICE.

Engine design (see docs/f3-class-spell-paths.md#adventure-authoring-follow-up):
- Zero free-form reactions are inferred from spell names: every reaction fires ONLY
  from explicit `AdventureIR.reactions` declarations (trigger, witnesses, check,
  consequences, persistence, and reset policy).
- Recognition checks are cached per `(rule_id, witness_id, instance_key)` until
  the rule's declared reset trigger fires (or a new disguise instance is cast).
- Opt-in `AdventureIR.condition_mechanics` and `EncounterTerrain.noise_penalty_spec`
  activate concrete mechanics only when explicitly declared; legacy inert tags
  (`injured_shoulder`, `noise_penalty` without spec) remain unchanged.
"""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Any

from adventure.ir_contract import (
    REACTION_ALERT_RANK,
    ConditionMechanic,
    NoisePenaltySpec,
    NpcReactionRule,
    ReactionConsequence,
    ReactionWitnessSpec,
)
from models import NpcReactionView, Unit, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.checks import ability_for, check_bonus, resolve_ability_check, resolve_skill_check
from srd.components import has_costly_or_consumed_material
from srd.metamagic import COSTS as METAMAGIC_COSTS, known as metamagic_known

if TYPE_CHECKING:
    from adventure.ir import Encounter
    from adventure.world import WorldSession

_TEXT_CATALOG_CACHE: dict[str, dict[str, str]] = {}


def _empty_reaction_state() -> dict[str, Any]:
    return {
        "witness_alerts": {},       # witness_id -> "unaware" | "wary" | "alerted" | "hostile"
        "alert_meta": {},           # witness_id -> {"reset": str, "reset_round": int | None, "reset_flag": str | None, "location": str}
        "refused_actors": {},       # actor_id -> {"rule_id": str, "reason": str, "reset": str, "reset_round": int | None, "reset_flag": str | None, "location": str}
        "alerted_encounters": [],   # list[encounter_id]
        "checks": {},               # f"{rule_id}:{witness_id}:{instance_key}" -> {...}
        "fired_rules": {},          # f"{rule_id}:{witness_id}" -> {"persistence": str, "visit_key": str, "reset": str, "reset_round": int | None, "reset_flag": str | None, "location": str}
        "visit_counts": {},         # location_id -> int
        "recent_events": [],        # list[dict] for HUD / diagnostics
    }


def _normalize_reaction_state(raw: dict[str, Any] | None) -> dict[str, Any]:
    base = _empty_reaction_state()
    if isinstance(raw, dict):
        for key, default in base.items():
            val = raw.get(key)
            if isinstance(default, dict) and isinstance(val, dict):
                base[key] = deepcopy(val)
            elif isinstance(default, list) and isinstance(val, list):
                base[key] = deepcopy(val)
    return base


def _load_approved_text_map(catalog_name: str) -> dict[str, str]:
    cached = _TEXT_CATALOG_CACHE.get(catalog_name)
    if cached is not None:
        return cached
    from adventure.loader import load_catalog_fast as load_catalog

    catalog = load_catalog(catalog_name, approved=True)
    mapping = {asset.id: asset.text for asset in catalog.assets}
    _TEXT_CATALOG_CACHE[catalog_name] = mapping
    return mapping


class W4ReactionsWorld:
    """Mixin for authored NPC/guard reactions, Subtle Spell exploration toggle, and opt-in metadata mechanics."""

    def _reactions_init(self: WorldSession, saved: dict[str, Any] | None = None) -> None:
        self.reaction_state: dict[str, Any] = _normalize_reaction_state(saved)
        visits = self.reaction_state["visit_counts"]
        visits.setdefault(self.location_id, 1)

    def _reactions_snapshot(self: WorldSession) -> dict[str, Any]:
        return deepcopy(self.reaction_state)

    # ------------------------------------------------------------------
    # Opt-in authored metadata mechanics (injured_shoulder / noise_penalty)
    # ------------------------------------------------------------------

    def _record_authored_condition(self: WorldSession, condition_id: str) -> None:
        self.party_conditions.add(condition_id)
        mech = self.ir.condition_mechanic(condition_id)
        if mech is not None and mech.duration_rounds is not None:
            expiries = self.equipment_state.setdefault("authored_condition_expiry", {})
            if isinstance(expiries, dict):
                expiries[condition_id] = self.elapsed_rounds + mech.duration_rounds

    def _active_condition_mechanics(self: WorldSession) -> list[ConditionMechanic]:
        if not self.ir.condition_mechanics or not self.party_conditions:
            return []
        result: list[ConditionMechanic] = []
        for cond in sorted(self.party_conditions):
            mech = self.ir.condition_mechanic(cond)
            if mech is not None:
                result.append(mech)
        return result

    def _authored_condition_disadvantage(
        self: WorldSession,
        *,
        ability: str | None = None,
        skill: str | None = None,
    ) -> tuple[bool, list[str]]:
        from srd.checks import SKILL_ABILITY

        eff_ability = ability or (SKILL_ABILITY.get(skill) if skill else None)
        disadv = False
        tags: list[str] = []
        for mech in self._active_condition_mechanics():
            hit = False
            if eff_ability and eff_ability in mech.disadvantage_abilities:
                hit = True
            if skill and skill in mech.disadvantage_skills:
                hit = True
            if hit:
                disadv = True
                label = mech.label or mech.id.replace("_", " ").title()
                tags.append(f"{label}: Disadvantage")
        return disadv, tags

    def _authored_noise_spec(self: WorldSession, location_id: str | None = None) -> NoisePenaltySpec | None:
        loc_id = location_id or self.location_id
        enc = self.ir.encounter_at(loc_id)
        if enc is None:
            return None
        return enc.terrain.noise_penalty_spec

    def _clear_authored_conditions_on(self: WorldSession, trigger: str) -> list[str]:
        cleared: list[str] = []
        for mech in list(self._active_condition_mechanics()):
            if trigger in mech.clears_on:
                self.party_conditions.discard(mech.id)
                expiries = self.equipment_state.get("authored_condition_expiry")
                if isinstance(expiries, dict):
                    expiries.pop(mech.id, None)
                cleared.append(mech.label or mech.id.replace("_", " ").title())
        if cleared:
            self._note_learned(f"Cleared condition(s): {', '.join(cleared)}.")
        return cleared

    def _tick_authored_conditions(self: WorldSession, rounds: int) -> None:
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        expiries = self.equipment_state.get("authored_condition_expiry")
        if not isinstance(expiries, dict):
            return
        for cond in [k for k, exp in expiries.items() if int(exp) <= new_round]:
            expiries.pop(cond, None)
            self.party_conditions.discard(cond)

    def _apply_authored_conditions_to_arena(self: WorldSession, encounter: Encounter) -> None:
        """Apply opt-in authored ConditionMechanic penalties to party units entering combat."""
        mechs = self._active_condition_mechanics()
        if not mechs:
            for unit in self.game.units.values():
                if unit.controller == "player":
                    unit.spell_modifiers.pop("authored_attack_disadvantage", None)
            return
        attack_abilities: list[str] = []
        speed_penalty = 0
        for mech in mechs:
            for ab in mech.attack_disadvantage_abilities:
                if ab not in attack_abilities:
                    attack_abilities.append(ab)
            speed_penalty += mech.speed_penalty_feet
        for unit in self.game.units.values():
            if unit.controller != "player":
                continue
            if attack_abilities:
                unit.spell_modifiers["authored_attack_disadvantage"] = {
                    "abilities": list(attack_abilities),
                    "sources": [m.id for m in mechs if m.attack_disadvantage_abilities],
                }
            else:
                unit.spell_modifiers.pop("authored_attack_disadvantage", None)
            if speed_penalty > 0:
                unit.speed_feet = max(5, unit.speed_feet - speed_penalty)
                unit.movement_max = max(1.0, float(unit.speed_feet) / 5.0)
                unit.movement_remaining = min(unit.movement_remaining, unit.movement_max)

    # ------------------------------------------------------------------
    # Exploration Subtle Spell toggle (Sorcerer Metamagic, SRD p. 67)
    # ------------------------------------------------------------------

    def _w4_subtle_spell_actions(self: WorldSession) -> list[WorldActionView]:
        """Expose a zero-cost Subtle Spell ready/cancel toggle for Sorcerers in exploration."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None or not metamagic_known(caster, "subtle"):
                continue
            eligible = self._w4_caster_eligible(caster)
            sp = caster.feature_uses.get("sorcery_points", 0)
            cost = METAMAGIC_COSTS["subtle"]
            if caster.metamagic_readied == "subtle":
                rows.append(
                    WorldActionView(
                        id=f"spell-subtle:cancel:{caster.id}",
                        label=f"Cancel Subtle Spell ({caster.name} — active for next spell, 1 SP)",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            else:
                reason = (
                    None
                    if (eligible and sp >= cost)
                    else ("This hero cannot channel Metamagic right now." if not eligible else "No Sorcery Points remaining.")
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-subtle:ready:{caster.id}",
                        label=f"Ready Subtle Spell ({caster.name}, 1 SP — hides V/S casting from witnesses)",
                        verb="utility_spell",
                        enabled=eligible and sp >= cost,
                        reason=reason,
                    )
                )
        return rows

    def _w4_subtle_toggle_action(self: WorldSession, action_id: str) -> bool:
        units = self._resource_units()
        if action_id.startswith("spell-subtle:ready:"):
            uid = action_id.removeprefix("spell-subtle:ready:")
            caster = units.get(uid)
            cost = METAMAGIC_COSTS["subtle"]
            if (
                caster is None
                or not self._w4_caster_eligible(caster)
                or not metamagic_known(caster, "subtle")
                or caster.feature_uses.get("sorcery_points", 0) < cost
            ):
                raise ValueError("Subtle Spell cannot be readied right now.")
            caster.metamagic_readied = "subtle"
            self._note_learned(
                f"{caster.name} readies Subtle Spell (1 Sorcery Point on next spell; suppresses visible/verbal casting unless costly Material is required)."
            )
            return True
        if action_id.startswith("spell-subtle:cancel:"):
            uid = action_id.removeprefix("spell-subtle:cancel:")
            caster = units.get(uid)
            if caster is not None and caster.metamagic_readied == "subtle":
                caster.metamagic_readied = ""
                self._note_learned(f"{caster.name} releases readied Subtle Spell (0 Sorcery Points spent).")
            return True
        return False

    def _w4_consume_exploration_subtle(self: WorldSession, caster: Unit | None, spell_id: str) -> bool:
        """Consume readied Subtle Spell (1 SP) for an exploration spell cast, returning True if applied."""
        if caster is None or caster.metamagic_readied != "subtle":
            return False
        cost = METAMAGIC_COSTS["subtle"]
        if not metamagic_known(caster, "subtle") or caster.feature_uses.get("sorcery_points", 0) < cost:
            caster.metamagic_readied = ""
            return False
        caster.feature_uses["sorcery_points"] -= cost
        caster.metamagic_readied = ""
        return True

    # ------------------------------------------------------------------
    # Active disguise inspection (Disguise Self & Alter Self)
    # ------------------------------------------------------------------

    def _w4_alter_self_active_for(self: WorldSession, actor) -> dict | None:
        uid = getattr(actor, "id", None)
        if not uid:
            return None
        bag = self.equipment_state.get("alter_self_appearances")
        if not isinstance(bag, dict):
            return None
        row = bag.get(uid)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            bag.pop(uid, None)
            return None
        unit = self._resource_units().get(uid)
        if unit is not None and unit.concentrating_ability != "alter_self":
            bag.pop(uid, None)
            return None
        return row

    def _w4_any_disguise_active(self: WorldSession) -> tuple[str, Unit, dict] | None:
        """Return (kind, caster_unit, metadata) for the first disguised living hero in the party."""
        units = self._resource_units()
        for slot in self.party_slots:
            unit = units.get(slot.id)
            if unit is None or unit.hp <= 0 or unit.dead:
                continue
            disguise = self._w4_disguise_active_for(unit)
            if disguise is not None:
                return ("disguise_self", unit, disguise)
            alter = self._w4_alter_self_active_for(unit)
            if alter is not None:
                return ("alter_self", unit, alter)
            seeming_bag = self.equipment_state.get("seeming_disguises")
            seeming_entry = (
                seeming_bag.get(unit.id)
                if isinstance(seeming_bag, dict)
                else unit.spell_modifiers.get("seeming")
            )
            if isinstance(seeming_entry, dict) and int(seeming_entry.get("rounds_left", 0)) > 0:
                return ("seeming", unit, dict(seeming_entry))
            # Also honor combat-applied Alter Self appearance mode persisted on unit.status_sources
            for src in unit.status_sources:
                if src.get("spell") == "alter_self" and src.get("mode") == "appearance":
                    return (
                        "alter_self",
                        unit,
                        {
                            "caster_id": unit.id,
                            "caster_name": unit.name,
                            "persona_id": str(src.get("appearance") or "appearance"),
                            "persona_label": str(src.get("appearance") or "Altered appearance"),
                            "cast_round": int(src.get("cast_round", 0)),
                        },
                    )
        return None

    # ------------------------------------------------------------------
    # Witness alert, refusal, and reset queries
    # ------------------------------------------------------------------

    def _reaction_witness_alert(self: WorldSession, witness_id: str) -> str:
        alerts = self.reaction_state.get("witness_alerts", {})
        return str(alerts.get(witness_id, "unaware"))

    def _reaction_alert_at_least(self: WorldSession, witness_id: str, min_level: str) -> bool:
        current = self._reaction_witness_alert(witness_id)
        return REACTION_ALERT_RANK.get(current, 0) >= REACTION_ALERT_RANK.get(min_level, 0)

    def _reaction_actor_refused_reason(self: WorldSession, actor_id: str) -> str | None:
        from adventure.world_spells_l4_l6.magic_jar import refused_reason
        if reason := refused_reason(self, actor_id):
            return reason
        refused = self.reaction_state.get("refused_actors", {})
        row = refused.get(actor_id)
        if not isinstance(row, dict):
            return None
        return str(row.get("reason") or "Refuses to speak with you right now.")

    def _reaction_reset_on(
        self: WorldSession,
        reset_kind: str,
        *,
        location_id: str | None = None,
        flag: str | None = None,
    ) -> None:
        """Apply declared persistence/reset rules for reactions."""
        rs = self.reaction_state
        now = self.elapsed_rounds

        def _should_clear(meta: dict[str, Any]) -> bool:
            r = meta.get("reset", "none")
            if reset_kind == "leave_location":
                if meta.get("persistence") == "per_visit" and (
                    location_id is None or meta.get("location") == location_id
                ):
                    return True
                return r == "leave_location" and (location_id is None or meta.get("location") == location_id)
            if reset_kind == "short_rest":
                return r == "short_rest"
            if reset_kind == "long_rest":
                return r in {"short_rest", "long_rest"}
            if reset_kind == "elapsed_rounds":
                rr = meta.get("reset_round")
                return r == "elapsed_rounds" and rr is not None and int(rr) <= now
            if reset_kind == "disguise_ended":
                return r == "disguise_ended"
            if reset_kind == "flag_set":
                return r == "flag_set" and flag is not None and meta.get("reset_flag") == flag
            return False

        # Clear refused actors
        refused = rs.get("refused_actors", {})
        for aid in [k for k, v in refused.items() if isinstance(v, dict) and _should_clear(v)]:
            refused.pop(aid, None)

        # Clear witness alerts whose reset condition fired
        alert_meta = rs.get("alert_meta", {})
        alerts = rs.get("witness_alerts", {})
        for wid in [k for k, v in alert_meta.items() if isinstance(v, dict) and _should_clear(v)]:
            alert_meta.pop(wid, None)
            alerts.pop(wid, None)

        # Clear cached checks
        checks = rs.get("checks", {})
        for ckey in [k for k, v in checks.items() if isinstance(v, dict) and _should_clear(v)]:
            checks.pop(ckey, None)

        # Clear fired_rules entries
        fired = rs.get("fired_rules", {})
        for fkey in [k for k, v in fired.items() if isinstance(v, dict) and _should_clear(v)]:
            fired.pop(fkey, None)

    def _reaction_on_enter_location(self: WorldSession, prev_location: str, new_location: str) -> None:
        if prev_location != new_location:
            self._reaction_reset_on("leave_location", location_id=prev_location)
        visits = self.reaction_state.setdefault("visit_counts", {})
        visits[new_location] = int(visits.get(new_location, 0)) + 1
        # Check disguise reactions on arrival in a witness location
        disguise_info = self._w4_any_disguise_active()
        if disguise_info is not None:
            self._emit_reaction("disguise", location_id=new_location, disguise_info=disguise_info)
        # Check lighting reactions on arrival if party carries bright/magical light
        if self._party_has_bright_or_magical_light():
            self._emit_reaction("lighting", location_id=new_location, sub_trigger="arrive_lit")

    def _party_has_bright_or_magical_light(self: WorldSession) -> bool:
        from srd.carried_light import projection
        from srd.w4_utility import unit_magical_light_label

        units = self._resource_units()
        for slot in self.party_slots:
            unit = units.get(slot.id)
            if unit is not None and unit_magical_light_label(unit) is not None:
                return True
            if slot.record is not None:
                proj = projection(slot.record.model_copy(deep=True))
                if proj and not proj.get("hooded"):
                    return True
        return False

    # ------------------------------------------------------------------
    # Core Reaction Evaluator
    # ------------------------------------------------------------------

    def _reaction_resolve_message(self: WorldSession, cons: ReactionConsequence) -> str:
        if cons.message_ref:
            cat_name = cons.message_catalog or self.ir.adventure.id.removeprefix("adv.")
            mapping = _load_approved_text_map(cat_name)
            text = mapping.get(cons.message_ref)
            if text:
                return text
        return cons.message

    def _actor_home_locations(self: WorldSession, actor_id: str) -> set[str]:
        locs: set[str] = set()
        actor = next((a for a in self.ir.actors if a.id == actor_id), None)
        if actor is not None and actor.location:
            locs.add(actor.location)
        for loc in self.ir.locations:
            if actor_id in loc.contains:
                locs.add(loc.id)
        return locs

    def _reaction_witness_eligible(
        self: WorldSession,
        witness: ReactionWitnessSpec,
        location_id: str,
    ) -> tuple[bool, str, str]:
        """Return (eligible, witness_id, witness_display_name)."""
        if witness.actor_id:
            actor = next((a for a in self.ir.actors if a.id == witness.actor_id), None)
            if actor is None or actor.role == "corpse":
                return False, witness.actor_id, witness.actor_id
            # Escorted/freed prisoners who already returned home are no longer at the old location
            if self.prisoners.get(actor.id) == "returned":
                return False, actor.id, actor.name
            allowed_locs = set(witness.locations) if witness.locations else self._actor_home_locations(actor.id)
            if location_id not in allowed_locs:
                return False, actor.id, actor.name
            # Visual check: in a dark room without light, sight-only witness cannot perceive visual triggers
            if witness.requires_sight and not witness.requires_hearing:
                if self._dark_without_light():
                    return False, actor.id, actor.name
            return True, actor.id, actor.name

        if witness.encounter_id:
            enc = next((e for e in self.ir.encounters if e.id == witness.encounter_id), None)
            if enc is None or enc.id in self.cleared_encounters:
                return False, witness.encounter_id, witness.encounter_id
            allowed_locs = set(witness.locations) if witness.locations else {enc.location}
            if location_id not in allowed_locs:
                return False, enc.id, enc.id
            if witness.requires_sight and not witness.requires_hearing and location_id == enc.location:
                if self._dark_without_light():
                    return False, enc.id, enc.id
            label = enc.id.removeprefix("encounter.").replace("_", " ").title()
            return True, enc.id, label

        return False, "", ""

    def _reaction_instance_key(
        self: WorldSession,
        rule: NpcReactionRule,
        location_id: str,
        disguise_info: tuple[str, Unit, dict] | None,
    ) -> str:
        if rule.trigger == "disguise" and disguise_info is not None:
            d_kind, caster, meta = disguise_info
            persona = meta.get("persona_id") or meta.get("persona_label") or "disguise"
            cast_round = meta.get("cast_round", 0)
            return f"{d_kind}:{caster.id}:{persona}:{cast_round}"
        if rule.persistence == "per_visit":
            seq = int(self.reaction_state.get("visit_counts", {}).get(location_id, 1))
            return f"visit:{location_id}:{seq}"
        if rule.persistence in {"once", "permanent"}:
            return "permanent"
        return "active"

    def _reaction_roll_check(
        self: WorldSession,
        rule: NpcReactionRule,
        witness: ReactionWitnessSpec,
        witness_name: str,
        *,
        location_id: str,
        disguise_info: tuple[str, Unit, dict] | None,
        noise_spec: NoisePenaltySpec | None,
    ) -> tuple[bool, int | None, int | None, int | None, str]:
        """Return (detected, d20_roll, total, dc, summary_detail)."""
        check = rule.check
        mode = check.mode
        dc = check.dc

        # Alter Self (SRD p. 107) is a physical transformation, not an illusion:
        # witness Study Investigation vs Spell Save DC does NOT pierce it.
        is_alter_self = disguise_info is not None and disguise_info[0] == "alter_self"
        if is_alter_self and mode == "witness_investigation_vs_spell_dc":
            mode = check.alter_self_mode or "witness_insight_vs_deception"
            if check.alter_self_dc is not None:
                dc = check.alter_self_dc

        if mode == "automatic":
            return True, None, None, None, ""

        # Witness hearing / distraction modifiers
        hearing_trigger = rule.trigger == "suspicious_sound" or (witness.requires_hearing and not witness.requires_sight)
        witness_disadv = False
        witness_flat_mod = 0
        if noise_spec is not None and hearing_trigger:
            if noise_spec.perception_hearing_disadvantage or noise_spec.suppresses_suspicious_sounds:
                witness_disadv = True
            witness_flat_mod += noise_spec.penalty_modifier
        if self._w4_enthrall_active_here() is not None and mode in {
            "witness_perception_vs_stealth",
            "witness_check",
            "witness_investigation_vs_spell_dc",
            "witness_insight_vs_deception",
        }:
            # SRD p. 128 Enthrall: -10 penalty to Wisdom (Perception) checks (disadv / penalty)
            if mode == "witness_perception_vs_stealth" or check.witness_skill == "perception":
                witness_flat_mod -= 10

        def _witness_d20(bonus: int, target_dc: int) -> tuple[bool, int, int]:
            if witness_disadv:
                r1, r2 = self.dice.d20(), self.dice.d20()
                raw = min(r1, r2)
            else:
                raw = self.dice.d20()
            total = raw + bonus + witness_flat_mod
            return total >= target_dc, raw, total

        if mode == "witness_investigation_vs_spell_dc":
            if disguise_info is not None:
                _, caster, meta = disguise_info
                target_dc = int(meta.get("dc") or unit_spell_save_dc(caster, "disguise_self"))
            else:
                target_dc = dc or 12
            detected, raw, total = _witness_d20(witness.investigation_bonus, target_dc)
            return (
                detected,
                raw,
                total,
                target_dc,
                f"{witness_name} Investigation {total} vs DC {target_dc}",
            )

        if mode == "witness_insight_vs_deception":
            if dc is not None and disguise_info is None:
                target_dc = dc
            elif disguise_info is not None:
                _, caster, _ = disguise_info
                base_decep = 10 + check_bonus(caster, "deception")
                target_dc = max(dc or 10, base_decep)
            else:
                best = self._best_skill_actor("deception")
                target_dc = (10 + check_bonus(best, "deception")) if best is not None else (dc or 12)
            detected, raw, total = _witness_d20(witness.insight_bonus, target_dc)
            return (
                detected,
                raw,
                total,
                target_dc,
                f"{witness_name} Insight {total} vs DC {target_dc}",
            )

        if mode == "witness_perception_vs_stealth":
            best = self._best_skill_actor("stealth")
            if dc is not None:
                target_dc = dc
            elif best is not None:
                from srd.wave_b import pass_without_trace_bonus
                pwt = pass_without_trace_bonus(best, self._party_actors()) if isinstance(best, Unit) else 0
                target_dc = 10 + check_bonus(best, "stealth") + pwt
            else:
                target_dc = 12
            detected, raw, total = _witness_d20(witness.perception_bonus, target_dc)
            return (
                detected,
                raw,
                total,
                target_dc,
                f"{witness_name} Perception {total} vs DC {target_dc}",
            )

        if mode == "witness_check":
            skill = check.witness_skill or "perception"
            bonus_map = {
                "investigation": witness.investigation_bonus,
                "insight": witness.insight_bonus,
                "perception": witness.perception_bonus,
            }
            bonus = bonus_map.get(skill, witness.perception_bonus)
            target_dc = dc or 12
            detected, raw, total = _witness_d20(bonus, target_dc)
            return (
                detected,
                raw,
                total,
                target_dc,
                f"{witness_name} {skill.title()} {total} vs DC {target_dc}",
            )

        if mode == "party_check":
            skill = check.party_skill or "stealth"
            target_dc = dc or 12
            result = self._roll_party_skill(skill, target_dc)
            detected = not result.success
            return (
                detected,
                result.d20,
                result.total,
                target_dc,
                f"Party {skill.title()} {result.total} vs DC {target_dc}",
            )

        return True, None, None, None, ""

    def _emit_reaction(
        self: WorldSession,
        trigger: str,
        *,
        location_id: str | None = None,
        sub_trigger: str | None = None,
        caster: Unit | None = None,
        spell_id: str | None = None,
        subtle_used: bool = False,
        disguise_info: tuple[str, Unit, dict] | None = None,
    ) -> list[dict[str, Any]]:
        """Evaluate all declared `AdventureIR.reactions` matching this event."""
        if not self.ir.reactions or self.quest_failed:
            return []
        loc_id = location_id or self.location_id
        noise_spec = self._authored_noise_spec(loc_id)
        if trigger == "disguise" and disguise_info is None:
            disguise_info = self._w4_any_disguise_active()
            if disguise_info is None:
                return []

        events: list[dict[str, Any]] = []
        subtle_noted = False

        for rule in self.ir.reactions:
            if rule.trigger != trigger:
                continue
            if rule.locations and loc_id not in rule.locations:
                continue
            if rule.sub_triggers:
                candidates = {x for x in (sub_trigger, spell_id) if x}
                if disguise_info is not None:
                    candidates.add(disguise_info[0])
                    pid = disguise_info[2].get("persona_id")
                    if pid:
                        candidates.add(str(pid))
                if not (candidates & set(rule.sub_triggers)):
                    continue
            if rule.requires is not None:
                ok, _ = self._eval_condition(rule.requires)
                if not ok:
                    continue

            # Subtle Spell suppression for visible_casting (SRD p. 67):
            # suppresses V/S casting unless spell has a costly/consumed Material component.
            if trigger == "visible_casting" and subtle_used and rule.subtle_spell_suppresses:
                costly_m = bool(spell_id and has_costly_or_consumed_material(spell_id))
                if not costly_m:
                    if not subtle_noted:
                        self._note_learned("Subtle Spell conceals the casting from nearby witnesses.")
                        subtle_noted = True
                    continue

            # Opt-in noise_penalty_spec sound masking for automatic suspicious_sound rules
            if (
                trigger == "suspicious_sound"
                and noise_spec is not None
                and noise_spec.suppresses_suspicious_sounds
                and rule.check.mode == "automatic"
            ):
                self._note_learned("Ambient noise drowns out the sound before nearby guards can hear it.")
                continue

            for witness in rule.witnesses:
                eligible, witness_id, witness_name = self._reaction_witness_eligible(witness, loc_id)
                if not eligible:
                    continue

                fired_key = f"{rule.id}:{witness_id}"
                visit_seq = int(self.reaction_state.get("visit_counts", {}).get(loc_id, 1))
                visit_key = f"{loc_id}:{visit_seq}"
                existing_fired = self.reaction_state["fired_rules"].get(fired_key)
                if isinstance(existing_fired, dict):
                    if rule.persistence in {"once", "permanent"}:
                        continue
                    if rule.persistence == "per_visit" and existing_fired.get("visit_key") == visit_key:
                        continue
                    if rule.persistence == "until_reset" and rule.trigger != "disguise":
                        continue

                instance_key = self._reaction_instance_key(rule, loc_id, disguise_info)
                cache_key = f"{rule.id}:{witness_id}:{instance_key}"
                cached = self.reaction_state["checks"].get(cache_key)
                if isinstance(cached, dict):
                    # Recognition already resolved for this exact disguise/visit instance:
                    # do not re-roll or spam duplicate log lines.
                    continue

                detected, raw_d20, total, dc, detail = self._reaction_roll_check(
                    rule,
                    witness,
                    witness_name,
                    location_id=loc_id,
                    disguise_info=disguise_info,
                    noise_spec=noise_spec,
                )
                reset_round = (
                    (self.elapsed_rounds + rule.reset_rounds)
                    if (rule.reset == "elapsed_rounds" and rule.reset_rounds is not None)
                    else None
                )
                meta_record = {
                    "rule_id": rule.id,
                    "witness_id": witness_id,
                    "detected": detected,
                    "roll": raw_d20,
                    "total": total,
                    "dc": dc,
                    "round": self.elapsed_rounds,
                    "persistence": rule.persistence,
                    "visit_key": visit_key,
                    "reset": rule.reset,
                    "reset_round": reset_round,
                    "reset_flag": rule.reset_flag,
                    "location": loc_id,
                }
                self.reaction_state["checks"][cache_key] = meta_record
                self.reaction_state["fired_rules"][fired_key] = {
                    "persistence": rule.persistence,
                    "visit_key": visit_key,
                    "reset": rule.reset,
                    "reset_round": reset_round,
                    "reset_flag": rule.reset_flag,
                    "location": loc_id,
                }

                cons = rule.on_detected if detected else rule.on_undetected
                if cons is None:
                    events.append(meta_record)
                    continue

                if cons.alert_level is not None:
                    prev_level = self._reaction_witness_alert(witness_id)
                    if REACTION_ALERT_RANK.get(cons.alert_level, 0) >= REACTION_ALERT_RANK.get(prev_level, 0):
                        self.reaction_state["witness_alerts"][witness_id] = cons.alert_level
                        self.reaction_state["alert_meta"][witness_id] = {
                            "reset": rule.reset,
                            "reset_round": reset_round,
                            "reset_flag": rule.reset_flag,
                            "location": loc_id,
                            "persistence": rule.persistence,
                        }

                msg = self._reaction_resolve_message(cons)
                if cons.refuse_dialogue and witness.actor_id:
                    self.reaction_state["refused_actors"][witness.actor_id] = {
                        "rule_id": rule.id,
                        "reason": msg or f"{witness_name} refuses to speak with you.",
                        "reset": rule.reset,
                        "reset_round": reset_round,
                        "reset_flag": rule.reset_flag,
                        "location": loc_id,
                        "persistence": rule.persistence,
                    }

                if cons.alert_encounter:
                    alerted = self.reaction_state.setdefault("alerted_encounters", [])
                    if cons.alert_encounter not in alerted:
                        alerted.append(cons.alert_encounter)

                if msg:
                    prefix = f"[{detail}] " if detail else ""
                    self._note_learned(f"{prefix}{msg}")
                elif detail:
                    status_word = "spotted" if detected else "passed unnoticed"
                    self._note_learned(f"{detail} ({status_word}).")

                if cons.effects:
                    self._apply_effects(cons.effects)

                event_summary = {
                    "rule_id": rule.id,
                    "witness_id": witness_id,
                    "witness_name": witness_name,
                    "trigger": rule.trigger,
                    "detected": detected,
                    "alert_level": self._reaction_witness_alert(witness_id),
                    "detail": detail,
                    "message": msg,
                }
                recent = self.reaction_state.setdefault("recent_events", [])
                recent.append(event_summary)
                if len(recent) > 12:
                    del recent[:-12]
                events.append(event_summary)
                if self.mode == "combat" or self.quest_failed:
                    return events

        return events

    def _w4_finish_cast_reactions(
        self: WorldSession,
        caster: Unit | None,
        spell_id: str,
        *,
        sound: bool = False,
        light: bool = False,
        disguise: bool = False,
    ) -> None:
        """Emit declared exploration casting / sound / lighting / disguise reactions after a spell resolves."""
        subtle_used = self._w4_consume_exploration_subtle(caster, spell_id)
        self._emit_reaction(
            "visible_casting",
            caster=caster,
            spell_id=spell_id,
            sub_trigger=spell_id,
            subtle_used=subtle_used,
        )
        if self.mode != "explore" or self.quest_failed:
            return
        if sound:
            self._emit_reaction("suspicious_sound", caster=caster, spell_id=spell_id, sub_trigger=spell_id)
        if self.mode != "explore" or self.quest_failed:
            return
        if light:
            self._emit_reaction("lighting", caster=caster, spell_id=spell_id, sub_trigger=spell_id)
        if self.mode != "explore" or self.quest_failed:
            return
        if disguise:
            self._emit_reaction("disguise", caster=caster, spell_id=spell_id, sub_trigger=spell_id)

    def _reaction_views(self: WorldSession) -> list[NpcReactionView]:
        """Project active witness alert badges relevant to the current location."""
        loc = self._location()
        here_witnesses: list[tuple[str, str]] = []
        seen: set[str] = set()
        for ref in loc.contains:
            if ref.startswith("actor."):
                actor = self.ir.actor(ref)
                if actor.id not in seen:
                    here_witnesses.append((actor.id, actor.name))
                    seen.add(actor.id)
        for actor in self.ir.actors:
            if actor.location == loc.id and actor.id not in seen:
                here_witnesses.append((actor.id, actor.name))
                seen.add(actor.id)
        enc = self.ir.encounter_at(loc.id)
        if enc is not None and enc.id not in self.cleared_encounters and enc.id not in seen:
            label = enc.id.removeprefix("encounter.").replace("_", " ").title()
            here_witnesses.append((enc.id, label))
            seen.add(enc.id)
        # Also show unresolved encounters alerted from this location (e.g., loud sound or light spilling down a passage).
        alert_meta = self.reaction_state.get("alert_meta", {})
        for wid, meta in alert_meta.items():
            if wid in seen or not wid.startswith("encounter.") or wid in self.cleared_encounters:
                continue
            if isinstance(meta, dict) and meta.get("location") == loc.id:
                label = wid.removeprefix("encounter.").replace("_", " ").title()
                here_witnesses.append((wid, label))
                seen.add(wid)

        rows: list[NpcReactionView] = []
        alerts = self.reaction_state.get("witness_alerts", {})
        alerted_encs = set(self.reaction_state.get("alerted_encounters", []))
        for wid, wname in here_witnesses:
            level = str(alerts.get(wid, "alerted" if wid in alerted_encs else "unaware"))
            refused_reason = self._reaction_actor_refused_reason(wid)
            if level == "unaware" and refused_reason is None:
                continue
            rows.append(
                NpcReactionView(
                    witness_id=wid,
                    witness_name=wname,
                    alert_level=level,  # type: ignore[arg-type]
                    refused_dialogue=refused_reason is not None,
                    note=refused_reason,
                )
            )
        return rows
