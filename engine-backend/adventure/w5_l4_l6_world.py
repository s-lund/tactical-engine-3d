"""Exploration consumers for Level 4–6 SRD 5.2 spells in WorldSession.

Canonical rules (Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Aura of Life (p. 111)
- Death Ward (p. 122)
- Freedom of Movement (p. 134)
- Arcane Eye (p. 110)
- Greater Restoration (p. 137)
- Mass Cure Wounds (p. 147)
- Tree Stride (p. 170)
- Legend Lore (p. 144)
- Raise Dead (p. 157)
- Heal (p. 139)
- Heroes' Feast (p. 140)
- True Seeing (p. 171)
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from models import Unit, WorldActionView
from srd.abilities import spellcasting_modifier
from srd.c5_l4_l6_spells import (
    L4_L6_EXPLORATION_SPELLS,
    available_l4_l6_ranks,
    spend_l4_l6_slot,
)
from srd.dice import Dice
from srd.dying import recover_consciousness
from srd.feature_rules import is_subclass
from srd.spells_l4_l6.magic_jar import in_vessel, own, soul_only
from srd.c5_warlock import consume_warlock_free_cast, warlock_free_cast_available
from srd.spell_benefits import age_held_globe, end_feast_hp, feast_expired, start_feast
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from adventure.world import WorldSession

ONE_MINUTE_ROUNDS = 10
TEN_MINUTES_ROUNDS = 100
ONE_HOUR_ROUNDS = 600
EIGHT_HOURS_ROUNDS = 4800
TWENTY_FOUR_HOURS_ROUNDS = 14400
TEN_DAYS_ROUNDS = 144000

GREATER_RESTORATION_COST_GP = 100
LEGEND_LORE_COST_GP = 250
RAISE_DEAD_COST_GP = 500
HEROES_FEAST_COST_GP = 1000
TRUE_SEEING_COST_GP = 25


def recover_raise_dead_penalty_on_long_rest(unit: Unit) -> int:
    """Raise Dead (p. 157): reduce the -4 D20 Test penalty by 1 after each Long Rest."""
    cur = int(unit.feature_uses.get("raise_dead_penalty", 0))
    if cur <= 0:
        return 0
    nxt = max(0, cur - 1)
    if nxt > 0:
        unit.feature_uses["raise_dead_penalty"] = nxt
    else:
        unit.feature_uses.pop("raise_dead_penalty", None)
        unit.conditions = [c for c in unit.conditions if c != "raise_dead_ordeal"]
    return nxt


def _unit_has_spell(unit: Unit, spell_id: str) -> bool:
    if spell_id in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    if sel is not None and spell_id in (sel.prepared or []):
        return True
    return False


def _apply_world_status(
    caster: Unit,
    target: Unit,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 4,
) -> None:
    remove_status(target, spell=spell, source=caster.id)
    target.status_sources.append({
        "spell": spell,
        "source": caster.id,
        "side": caster.controller,
        "conditions": list(conditions),
        "rounds": rounds,
        "concentration": concentration,
        "slot": slot,
    })
    sync_status(target)


class W5L4L6SpellsWorld:
    """Exploration-mode actions, resolution, and duration ticking for L4–L6 spells."""

    # ------------------------------------------------------------------
    # Shared slot & currency helpers
    # ------------------------------------------------------------------

    def _w5_true_seeing_reason(self: WorldSession, caster: Unit) -> str | None:
        """Why True Seeing can't be cast; Mystic Arcanum needs no slot (Warlock, rules/SRD_CC_v5.2.pdf)."""
        return None if warlock_free_cast_available(caster, "true_seeing") else self._w5_slot_status(caster, 6)[1]

    def _w5_slot_status(self: WorldSession, caster: Unit, min_level: int) -> tuple[bool, str | None, str]:
        ranks = available_l4_l6_ranks(caster, min_level)
        if ranks:
            return True, None, f"L{ranks[0]} slot"
        return False, f"No level {min_level}+ spell slots remaining.", f"L{min_level}+ slot"

    def _w5_gp_afford(self: WorldSession, gp: int, item_label: str) -> tuple[bool, str | None, str]:
        if hasattr(self, "_w4_gp_afford"):
            return self._w4_gp_afford(gp, item_label)
        if self.currency >= gp:
            return True, None, f"{gp} gp"
        return False, f"Requires {item_label} worth {gp} gp (consumed by the spell).", f"{gp} gp"

    def _w5_gp_spend(self: WorldSession, gp: int, item_label: str) -> str:
        if hasattr(self, "_w4_gp_spend"):
            return self._w4_gp_spend(gp, item_label)
        ok, reason, label = self._w5_gp_afford(gp, item_label)
        if not ok:
            raise ValueError(reason or f"Not enough funds for {item_label}.")
        self.currency -= gp
        return label

    def _w5_sync_hp(self: WorldSession, unit: Unit) -> None:
        self.party_hp[unit.id] = (unit.hp, unit.hp_max)
        for slot in self.party_slots:
            if slot.id == unit.id and slot.record is not None:
                slot.record.hp, slot.record.hp_max = own(unit, "hp"), own(unit, "hp_max")

    def _w5_needs_greater_restoration(self: WorldSession, target: Unit) -> bool:
        return bool(
            target.hp_max_reduction > 0
            or target.feature_uses.get("exhaustion", 0) > 0
            or "exhaustion" in target.conditions
            or any(c in target.conditions for c in ("charmed", "petrified", "bestow_curse", "cursed"))
            or any(e.get("spell") == "contact_other_plane" for e in target.status_sources)
            or (isinstance(target.spell_modifiers.get("ability_reductions"), dict) and bool(target.spell_modifiers["ability_reductions"]))
        )

    # ------------------------------------------------------------------
    # Exploration action builders
    # ------------------------------------------------------------------

    def _w5_l4_l6_utility_actions(self: WorldSession) -> list[WorldActionView]:
        """Build explore-mode WorldActionView rows for all 12 L4–L6 exploration spells."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            eligible = self._w4_caster_eligible(caster) if hasattr(self, "_w4_caster_eligible") else (caster.hp > 0 and not caster.dead)
            base_reason = None if eligible else f"{caster.name} cannot cast spells now."

            # 1. Greater Restoration (L5, 100 gp)
            if _unit_has_spell(caster, "greater_restoration"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 5)
                ok_gp, r_gp, gp_lbl = self._w5_gp_afford(GREATER_RESTORATION_COST_GP, "diamond dust")
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or target.dead or not self._w5_needs_greater_restoration(target):
                        continue
                    reason = base_reason or r_slot or r_gp
                    rows.append(WorldActionView(
                        id=f"spell-w5:greater_restoration:{caster.id}:{target.id}",
                        label=f"Cast Greater Restoration on {target.name} ({caster.name}, {gp_lbl})",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 2. Mass Cure Wounds (L5)
            if _unit_has_spell(caster, "mass_cure_wounds"):
                injured = [u for u in units.values() if not u.dead and u.hp < u.hp_max and not soul_only(u)]
                if injured:
                    ok_slot, r_slot, _ = self._w5_slot_status(caster, 5)
                    reason = base_reason or r_slot
                    rows.append(WorldActionView(
                        id=f"spell-w5:mass_cure_wounds:{caster.id}",
                        label=f"Cast Mass Cure Wounds ({caster.name}, 5d8+mod to up to 6 allies)",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 3. Heal (L6)
            if _unit_has_spell(caster, "heal"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 6)
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or target.dead:
                        continue
                    needs = target.hp < target.hp_max or any(c in target.conditions for c in ("blinded", "deafened", "poisoned"))
                    if not needs:
                        continue
                    reason = base_reason or r_slot
                    rows.append(WorldActionView(
                        id=f"spell-w5:heal:{caster.id}:{target.id}",
                        label=f"Cast Heal on {target.name} ({caster.name}, +70 HP & cure)",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 4. Raise Dead (L5, 1h, 500 gp)
            if _unit_has_spell(caster, "raise_dead"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 5)
                ok_gp, r_gp, gp_lbl = self._w5_gp_afford(RAISE_DEAD_COST_GP, "a diamond")
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or not target.dead:
                        continue
                    reason = base_reason or r_slot or r_gp
                    if "disintegrated" in target.conditions:
                        reason = f"{target.name} was disintegrated and cannot be restored by Raise Dead."
                    elif target.death_cause == "old_age":
                        reason = f"Raise Dead cannot restore {target.name} (died of old age)."
                    rows.append(WorldActionView(
                        id=f"spell-w5:raise_dead:{caster.id}:{target.id}",
                        label=f"Cast Raise Dead on {target.name} ({caster.name}, 1 hr, {gp_lbl})",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 5. Heroes' Feast (L6, 10m + 1h dining, 1,000 gp)
            if _unit_has_spell(caster, "heroes_feast"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 6)
                ok_gp, r_gp, gp_lbl = self._w5_gp_afford(HEROES_FEAST_COST_GP, "a gem-encrusted bowl")
                reason = base_reason or r_slot or r_gp
                rows.append(WorldActionView(
                    id=f"spell-w5:heroes_feast:{caster.id}",
                    label=f"Cast Heroes' Feast ({caster.name}, 24 hr buffs, {gp_lbl})",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                ))

            # 6. Arcane Eye (L4, Conc 1h)
            if _unit_has_spell(caster, "arcane_eye"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 4)
                reason = base_reason or r_slot
                rows.append(WorldActionView(
                    id=f"spell-w5:arcane_eye:{caster.id}",
                    label=f"Cast Arcane Eye ({caster.name}, scout adjacent passages, Conc 1 hr)",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                ))

            # 7. Legend Lore (L5, 10m, 250 gp)
            if _unit_has_spell(caster, "legend_lore"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 5)
                ok_gp, r_gp, gp_lbl = self._w5_gp_afford(LEGEND_LORE_COST_GP, "incense")
                reason = base_reason or r_slot or r_gp
                rows.append(WorldActionView(
                    id=f"spell-w5:legend_lore:{caster.id}",
                    label=f"Cast Legend Lore ({caster.name}, 10 min, {gp_lbl})",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                ))

            # 8. Tree Stride (L5, Conc 1m)
            if _unit_has_spell(caster, "tree_stride"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 5)
                reason = base_reason or r_slot
                rows.append(WorldActionView(
                    id=f"spell-w5:tree_stride:{caster.id}",
                    label=f"Cast Tree Stride ({caster.name}, step through living trees, Conc 1 min)",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                ))

            # 9. Freedom of Movement (L4, 1h)
            if _unit_has_spell(caster, "freedom_of_movement"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 4)
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or target.dead:
                        continue
                    reason = base_reason or r_slot
                    rows.append(WorldActionView(
                        id=f"spell-w5:freedom_of_movement:{caster.id}:{target.id}",
                        label=f"Cast Freedom of Movement on {target.name} ({caster.name}, 1 hr)",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 10. Death Ward (L4, 8h)
            if _unit_has_spell(caster, "death_ward"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 4)
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or target.dead:
                        continue
                    reason = base_reason or r_slot
                    rows.append(WorldActionView(
                        id=f"spell-w5:death_ward:{caster.id}:{target.id}",
                        label=f"Cast Death Ward on {target.name} ({caster.name}, 8 hr)",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 11. True Seeing (L6, 1h, 25 gp)
            if _unit_has_spell(caster, "true_seeing"):
                r_slot = self._w5_true_seeing_reason(caster)
                ok_gp, r_gp, gp_lbl = self._w5_gp_afford(TRUE_SEEING_COST_GP, "mushroom powder")
                for target_slot in self.party_slots:
                    target = units.get(target_slot.id)
                    if target is None or target.dead:
                        continue
                    reason = base_reason or r_slot or r_gp
                    rows.append(WorldActionView(
                        id=f"spell-w5:true_seeing:{caster.id}:{target.id}",
                        label=f"Cast True Seeing on {target.name} ({caster.name}, 120-ft Truesight, {gp_lbl})",
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    ))

            # 12. Aura of Life (L4, Conc 10m)
            if _unit_has_spell(caster, "aura_of_life"):
                ok_slot, r_slot, _ = self._w5_slot_status(caster, 4)
                reason = base_reason or r_slot
                rows.append(WorldActionView(
                    id=f"spell-w5:aura_of_life:{caster.id}",
                    label=f"Cast Aura of Life ({caster.name}, 30-ft Necrotic Res & HP-max ward, Conc 10 min)",
                    verb="utility_spell",
                    enabled=reason is None,
                    reason=reason,
                ))
        from adventure.world_spells_l4_l6 import collect_utility_actions
        rows.extend(collect_utility_actions(self, units))
        from adventure.world_spells_l7_l9 import collect_utility_actions as collect_l7_l9_actions
        rows.extend(collect_l7_l9_actions(self, units))
        return rows

    # ------------------------------------------------------------------
    # Exploration action dispatcher & resolvers
    # ------------------------------------------------------------------

    def _w5_l4_l6_action(self: WorldSession, action_id: str) -> bool:
        """Handle `spell-w5:<spell>:<caster>[:<target>]` exploration actions. Returns True if handled."""
        if action_id.startswith("spell-l7:"):
            from adventure.world_spells_l7_l9 import dispatch_l7_l9_world_action
            return dispatch_l7_l9_world_action(self, action_id)
        if not action_id.startswith("spell-w5:"):
            from adventure.world_spells_l4_l6 import dispatch_custom_world_action
            return dispatch_custom_world_action(self, action_id)
        parts = action_id.split(":")
        spell_id = parts[1]
        caster_id = parts[2]
        target_id = parts[3] if len(parts) > 3 else None
        # Two level 5 spells are catalogued with the Warlock (srd.c5_warlock).
        if spell_id not in L4_L6_EXPLORATION_SPELLS and spell_id not in {"contact_other_plane", "geas"}:
            raise ValueError(f"Unsupported exploration spell: {spell_id}")
        units = self._resource_units()
        caster = units.get(caster_id)
        if caster is None:
            raise ValueError("Caster not found in party.")
        if hasattr(self, "_w4_caster_eligible") and not self._w4_caster_eligible(caster):
            raise ValueError(f"{caster.name} cannot cast spells right now.")
        target = units.get(target_id) if target_id else None

        if spell_id == "greater_restoration":
            self._w5_resolve_greater_restoration(caster, target)
        elif spell_id == "mass_cure_wounds":
            self._w5_resolve_mass_cure_wounds(caster, units)
        elif spell_id == "heal":
            self._w5_resolve_heal(caster, target)
        elif spell_id == "raise_dead":
            self._w5_resolve_raise_dead(caster, target)
        elif spell_id == "heroes_feast":
            self._w5_resolve_heroes_feast(caster, units)
        elif spell_id == "arcane_eye":
            self._w5_resolve_arcane_eye(caster)
        elif spell_id == "legend_lore":
            self._w5_resolve_legend_lore(caster)
        elif spell_id == "tree_stride":
            self._w5_resolve_tree_stride(caster)
        elif spell_id == "freedom_of_movement":
            self._w5_resolve_freedom_of_movement(caster, target)
        elif spell_id == "death_ward":
            self._w5_resolve_death_ward(caster, target)
        elif spell_id == "true_seeing":
            self._w5_resolve_true_seeing(caster, target)
        elif spell_id == "aura_of_life":
            self._w5_resolve_aura_of_life(caster, units)
        else:
            from adventure.world_spells_l4_l6 import dispatch_spell_w5_action
            if not dispatch_spell_w5_action(
                self, action_id, spell_id=spell_id, caster=caster, target=target, units=units
            ):
                raise ValueError(f"Unsupported exploration spell: {spell_id}")
        return True

    def _w5_resolve_greater_restoration(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        if target is None or target.dead:
            raise ValueError("Choose a living party member for Greater Restoration.")
        if not self._w5_needs_greater_restoration(target):
            raise ValueError(f"{target.name} has no condition or reduction for Greater Restoration to cure.")
        self._w5_gp_spend(GREATER_RESTORATION_COST_GP, "diamond dust")
        rank = spend_l4_l6_slot(caster, 5)
        if target.hp_max_reduction > 0:
            restored = target.hp_max_reduction
            target.hp_max += restored
            target.hp_max_reduction = 0
            self._w5_sync_hp(target)
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, restoring +{restored} Hit Point maximum (now {target.hp_max})."
        elif target.feature_uses.get("exhaustion", 0) > 0 or "exhaustion" in target.conditions:
            cur = int(target.feature_uses.get("exhaustion", 1))
            nxt = max(0, cur - 1)
            if nxt:
                target.feature_uses["exhaustion"] = nxt
            else:
                target.feature_uses.pop("exhaustion", None)
                target.conditions = [c for c in target.conditions if c != "exhaustion"]
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, removing 1 level of Exhaustion."
        elif any(c in target.conditions for c in ("charmed", "petrified")):
            target.conditions = [c for c in target.conditions if c not in {"charmed", "petrified"}]
            target.status_sources = [
                e for e in target.status_sources if not (set(e.get("conditions", [])) & {"charmed", "petrified"})
            ]
            if not any(
                e.get("spell") in {"flesh_to_stone", "flesh_to_stone_permanent"}
                for e in target.status_sources
            ):
                target.spell_modifiers.pop("flesh_to_stone", None)
            sync_status(target)
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, ending Charmed/Petrified."
        elif any(e.get("spell") == "contact_other_plane" for e in target.status_sources):
            remove_status(target, spell="contact_other_plane")
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, mending the mind broken by Contact Other Plane."
        elif any(c in target.conditions for c in ("bestow_curse", "cursed")):
            remove_status(target, spell="bestow_curse")
            target.conditions = [c for c in target.conditions if c not in {"bestow_curse", "cursed"}]
            target.spell_modifiers.pop("bestow_curse", None)
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, lifting the curse."
        else:
            reds = target.spell_modifiers.pop("ability_reductions", {})
            for ab_attr, delta in reds.items():
                if hasattr(target, ab_attr):
                    setattr(target, ab_attr, int(getattr(target, ab_attr)) + int(delta))
            msg = f"{caster.name} casts Greater Restoration (L{rank}) on {target.name}, restoring reduced ability scores."
        self._note_learned(msg)

    def _w5_resolve_mass_cure_wounds(self: WorldSession, caster: Unit, units: dict[str, Unit]) -> None:
        injured = [u for u in units.values() if not u.dead and u.hp < u.hp_max and not soul_only(u)][:6]
        if not injured:
            raise ValueError("No injured party members to heal.")
        rank = spend_l4_l6_slot(caster, 5)
        dice = Dice(self.rng)
        dice_count = 5 + max(0, rank - 5)
        mod = spellcasting_modifier(caster)
        disciple = (2 + rank) if is_subclass(caster, "cleric", "life_domain") else 0
        raw = dice.roll(dice_count, 8) + mod + disciple
        healed_other = False
        notes: list[str] = []
        for ally in injured:
            gained = min(raw, max(0, ally.hp_max - max(0, ally.hp)))
            ally.hp = min(ally.hp_max, max(0, ally.hp) + gained)
            if ally.hp > 0:
                recover_consciousness(ally)
            self._w5_sync_hp(ally)
            if ally.id != caster.id and gained > 0:
                healed_other = True
            notes.append(f"{ally.name} +{gained}")
        if healed_other and is_subclass(caster, "cleric", "life_domain") and caster.class_level >= 6 and caster.hp < caster.hp_max:
            bh = min(2 + rank, caster.hp_max - caster.hp)
            if bh > 0:
                caster.hp += bh
                self._w5_sync_hp(caster)
                notes.append(f"{caster.name} +{bh} (Blessed Healer)")
        self._note_learned(f"{caster.name} casts Mass Cure Wounds (L{rank}): " + ", ".join(notes) + ".")

    def _w5_resolve_heal(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        if target is None or target.dead:
            raise ValueError("Choose a living party member for Heal.")
        cured = [c for c in ("blinded", "deafened", "poisoned") if c in target.conditions]
        if target.hp >= target.hp_max and not cured:
            raise ValueError(f"{target.name} is already at full Hit Points with no Blinded, Deafened, or Poisoned conditions.")
        rank = spend_l4_l6_slot(caster, 6)
        base_heal = 70 + 10 * max(0, rank - 6)
        disciple = (2 + rank) if is_subclass(caster, "cleric", "life_domain") else 0
        gained = min(base_heal + disciple, max(0, target.hp_max - max(0, target.hp)))
        target.hp = min(target.hp_max, max(0, target.hp) + gained)
        if target.hp > 0:
            recover_consciousness(target)
        for cond in cured:
            target.conditions = [c for c in target.conditions if c != cond]
        target.status_sources = [
            e for e in target.status_sources if not (set(e.get("conditions", [])) & {"blinded", "deafened", "poisoned"})
        ]
        sync_status(target)
        self._w5_sync_hp(target)
        extra = f" and cures {', '.join(c.title() for c in cured)}" if cured else ""
        self._note_learned(f"{caster.name} casts Heal (L{rank}) on {target.name}, restoring {gained} Hit Points ({target.hp}/{target.hp_max}){extra}.")

    def _w5_resolve_raise_dead(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        """Raise Dead (p. 157, rules/SRD_CC_v5.2.pdf): 1h, 500+ GP diamond, dead <= 10 days, 1 HP + -4 D20 Test penalty."""
        if target is None or not target.dead:
            raise ValueError("Choose a dead party member for Raise Dead.")
        if "disintegrated" in target.conditions:
            raise ValueError(f"{target.name} was disintegrated and requires True Resurrection or Wish.")
        if target.death_cause == "old_age":
            raise ValueError(f"Raise Dead cannot restore {target.name} (died of old age).")
        if (target.creature_type or "").lower() == "undead":
            raise ValueError("Raise Dead cannot restore an Undead creature.")
        if target.death_round is not None and (self.elapsed_rounds - target.death_round) > TEN_DAYS_ROUNDS:
            raise ValueError(f"{target.name} has been dead for more than 10 days.")
        self._w5_gp_spend(RAISE_DEAD_COST_GP, "a diamond")
        rank = spend_l4_l6_slot(caster, 5)
        self._elapse(ONE_HOUR_ROUNDS)
        target.dead = False
        target.death_round = None
        target.death_cause = "unknown"
        target.hp = 1
        recover_consciousness(target)
        # Neutralize poisons affecting target at death (p. 157).
        target.conditions = [c for c in target.conditions if c != "poisoned"]
        if "raise_dead_ordeal" not in target.conditions:
            target.conditions.append("raise_dead_ordeal")
        target.feature_uses["raise_dead_penalty"] = 4
        self._w5_sync_hp(target)
        self._note_learned(
            f"{caster.name} completes Raise Dead (L{rank}, 1 hour, 500 gp diamond): {target.name} returns to life with 1 Hit Point "
            f"and a -4 penalty to D20 Tests (reduces by 1 per Long Rest)."
        )

    def _w5_resolve_heroes_feast(self: WorldSession, caster: Unit, units: dict[str, Unit]) -> None:
        """Heroes' Feast (p. 140, rules/SRD_CC_v5.2.pdf): 10m + 1h dining, 1,000+ GP bowl; 24h Poison Res, Imm Frightened/Poisoned, +2d10 HP max & current."""
        self._w5_gp_spend(HEROES_FEAST_COST_GP, "a gem-encrusted bowl")
        rank = spend_l4_l6_slot(caster, 6)
        # "The beneficial effects don't set in until this hour is over."
        self._elapse(TEN_MINUTES_ROUNDS + ONE_HOUR_ROUNDS)
        dice = Dice(self.rng)
        bonus_hp = dice.roll(2, 10)
        partakers: list[str] = []
        for unit in units.values():
            # A creature at 0 Hit Points or a catatonic body can't dine (Magic Jar p. 146).
            if unit.dead or unit.hp <= 0 or in_vessel(unit):
                continue
            start_feast(unit, bonus_hp, self.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS)
            remove_status(unit, spell="heroes_feast")
            _apply_world_status(
                caster, unit, "heroes_feast", ["heroes_feast"],
                rounds=TWENTY_FOUR_HOURS_ROUNDS, concentration=False, slot=rank,
            )
            self._w5_sync_hp(unit)
            partakers.append(unit.name)
        self._note_learned(
            f"{caster.name} hosts a Heroes' Feast (L{rank}, 1,000 gp bowl): {', '.join(partakers)} gain Poison Resistance, "
            f"Immunity to Frightened and Poisoned, and +{bonus_hp} Hit Point maximum & current HP for 24 hours."
        )

    def _w5_resolve_arcane_eye(self: WorldSession, caster: Unit) -> None:
        """Arcane Eye (p. 110, rules/SRD_CC_v5.2.pdf): Conc 1h invisible scout revealing adjacent exits, hidden containers, and threats."""
        rank = spend_l4_l6_slot(caster, 4)
        if hasattr(self, "_w4_end_concentration"):
            self._w4_end_concentration(caster)
        caster.concentrating_ability = "arcane_eye"
        caster.concentration_rounds_left = ONE_HOUR_ROUNDS
        caster.concentration_target_ids = [caster.id]
        _apply_world_status(
            caster, caster, "arcane_eye", ["arcane_eye"],
            rounds=ONE_HOUR_ROUNDS, concentration=True, slot=rank,
        )
        loc = self._location()
        scouted: list[str] = []
        # Reveal hidden containers in current location & inspect adjacent exits.
        for ref in loc.contains:
            if ref.startswith("container.") and ref not in self.revealed_containers:
                self.revealed_containers.add(ref)
                scouted.append(f"spotted hidden {ref.replace('container.', '').replace('_', ' ')}")
        from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

        blocked_exits: list[str] = []
        for ex in loc.exits:
            dest = self.ir.location(ex.to) if hasattr(self.ir, "location") else None
            if dest is not None:
                sensor_blocked = (
                    sanctum_blocks(self, "divination_sensor", location_id=dest.id, crosses_boundary=True, target_inside=True)
                    or sanctum_blocks(self, "divination_sensor", location_id=loc.id, crosses_boundary=True, target_inside=True)
                    or sanctum_blocks(self, "vision", location_id=dest.id, crosses_boundary=True, target_inside=True)
                    or sanctum_blocks(self, "vision", location_id=loc.id, crosses_boundary=True, target_inside=True)
                )
                if sensor_blocked:
                    blocked_exits.append(dest.name)
                    scouted.append(f"{dest.name} (blocked by Private Sanctum)")
                    continue
                foes = [c for c in dest.contains if c.startswith("encounter.")]
                tag = f" ({len(foes)} active threat(s))" if foes else " (clear)"
                scouted.append(f"{dest.name}{tag}")
        self.equipment_state["arcane_eye"] = {
            "caster_id": caster.id,
            "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            "scouted_from": loc.id,
            "blocked_exits": blocked_exits,
        }
        summary = "; ".join(scouted) if scouted else "the nearby passages appear clear"
        self._note_learned(f"{caster.name}'s invisible Arcane Eye (L{rank}, 30-ft Darkvision) scouts ahead: {summary}.")

    def _w5_resolve_legend_lore(self: WorldSession, caster: Unit) -> None:
        """Legend Lore (p. 144, rules/SRD_CC_v5.2.pdf): 10m, 250+ GP incense; reveals significant lore about current landmark/adventure."""
        self._w5_gp_spend(LEGEND_LORE_COST_GP, "incense")
        rank = spend_l4_l6_slot(caster, 5)
        self._elapse(TEN_MINUTES_ROUNDS)
        loc = self._location()
        lore_bits: list[str] = [f"Site: {loc.name}"]
        if getattr(loc, "summary", ""):
            lore_bits.append(loc.summary)
        for ex in loc.exits[:3]:
            dest = self.ir.location(ex.to) if hasattr(self.ir, "location") else None
            if dest is not None:
                lore_bits.append(f"Leads toward {dest.name}")
        self.equipment_state.setdefault("legend_lore_findings", []).append({
            "location": loc.id,
            "caster_id": caster.id,
            "round": self.elapsed_rounds,
        })
        self._note_learned(
            f"{caster.name} invokes Legend Lore (L{rank}, 10 min, 250 gp incense): visions unveil ancient lore — "
            + " | ".join(lore_bits) + "."
        )

    def _w5_resolve_tree_stride(self: WorldSession, caster: Unit) -> None:
        """Tree Stride (p. 170, rules/SRD_CC_v5.2.pdf): Conc 1m stride between living trees in wooded areas."""
        rank = spend_l4_l6_slot(caster, 5)
        if hasattr(self, "_w4_end_concentration"):
            self._w4_end_concentration(caster)
        caster.concentrating_ability = "tree_stride"
        caster.concentration_rounds_left = ONE_MINUTE_ROUNDS
        caster.concentration_target_ids = [caster.id]
        _apply_world_status(
            caster, caster, "tree_stride", ["tree_stride"],
            rounds=ONE_MINUTE_ROUNDS, concentration=True, slot=rank,
        )
        from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

        loc = self._location()
        origin_blocked = sanctum_blocks(self, "teleportation", location_id=loc.id, crosses_boundary=True)
        exits: list[str] = []
        blocked_exits: list[str] = []
        if hasattr(self.ir, "location"):
            for ex in loc.exits:
                dest_loc = self.ir.location(ex.to)
                if origin_blocked or sanctum_blocks(self, "teleportation", location_id=ex.to, crosses_boundary=True):
                    blocked_exits.append(dest_loc.name)
                else:
                    exits.append(dest_loc.name)
        self.equipment_state["tree_stride"] = {
            "caster_id": caster.id,
            "expires_round": self.elapsed_rounds + ONE_MINUTE_ROUNDS,
            "location": loc.id,
            "linked_exits": exits,
            "blocked_exits": blocked_exits,
        }
        dest_note = f" Senses living trees linking toward: {', '.join(exits)}." if exits else ""
        if blocked_exits:
            dest_note += f" Private Sanctum blocks teleportation toward: {', '.join(blocked_exits)}."
        self._note_learned(f"{caster.name} attunes to the woodland with Tree Stride (L{rank}, 1 min).{dest_note}")

    def _w5_resolve_freedom_of_movement(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        """Freedom of Movement (p. 134): 1h buff persisting into combat."""
        if target is None or target.dead:
            raise ValueError("Choose a living party member for Freedom of Movement.")
        rank = spend_l4_l6_slot(caster, 4)
        # Using a Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf p. 134: one more
        # willing creature per slot level above 4. When only a higher slot is left,
        # companions share it in party order.
        others = [u for u in self._resource_units().values() if u.id != target.id and not u.dead]
        chosen = [target, *others[:max(0, rank - 4)]]
        for ally in chosen:
            _apply_world_status(
                caster, ally, "freedom_of_movement", ["freedom_of_movement"],
                rounds=ONE_HOUR_ROUNDS, concentration=False, slot=rank,
            )
            ally.timed_conditions["freedom_of_movement"] = ONE_HOUR_ROUNDS
            ally.conditions = [c for c in ally.conditions if c not in {"paralyzed", "restrained"}]
            ally.spell_modifiers["freedom_of_movement"] = {
                "ignore_difficult_terrain": True,
                "swim_speed_feet": ally.speed_feet,
                "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            }
        names = " and ".join(ally.name for ally in chosen)
        self._note_learned(f"{caster.name} casts Freedom of Movement (L{rank}, 1 hour) on {names}.")

    def _w5_resolve_death_ward(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        """Death Ward (p. 122): 8h ward persisting into combat."""
        if target is None or target.dead:
            raise ValueError("Choose a living party member for Death Ward.")
        rank = spend_l4_l6_slot(caster, 4)
        _apply_world_status(
            caster, target, "death_ward", ["death_ward"],
            rounds=EIGHT_HOURS_ROUNDS, concentration=False, slot=rank,
        )
        target.timed_conditions["death_ward"] = EIGHT_HOURS_ROUNDS
        target.spell_modifiers["death_ward"] = {"expires_round": self.elapsed_rounds + EIGHT_HOURS_ROUNDS}
        self._note_learned(f"{caster.name} casts Death Ward (L{rank}, 8 hours) on {target.name}.")

    def _w5_resolve_true_seeing(self: WorldSession, caster: Unit, target: Unit | None) -> None:
        """True Seeing (p. 171): 1h 120-ft Truesight, 25+ GP mushroom powder consumed."""
        if target is None or target.dead:
            raise ValueError("Choose a living party member for True Seeing.")
        if reason := self._w5_true_seeing_reason(caster):
            raise ValueError(reason)
        self._w5_gp_spend(TRUE_SEEING_COST_GP, "mushroom powder")
        rank = 6 if consume_warlock_free_cast(caster, "true_seeing") else spend_l4_l6_slot(caster, 6)
        _apply_world_status(
            caster, target, "true_seeing", ["true_seeing"],
            rounds=ONE_HOUR_ROUNDS, concentration=False, slot=rank,
        )
        target.timed_conditions["true_seeing"] = ONE_HOUR_ROUNDS
        target.spell_modifiers["true_seeing"] = {"expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS}
        # Truesight pierces illusions & reveals hidden containers in the current location.
        loc = self._location()
        revealed = []
        for ref in loc.contains:
            if ref.startswith("container.") and ref not in self.revealed_containers:
                self.revealed_containers.add(ref)
                revealed.append(ref.replace("container.", "").replace("_", " "))
        extra = f" Truesight reveals hidden: {', '.join(revealed)}." if revealed else ""
        self._note_learned(f"{caster.name} grants {target.name} True Seeing (L{rank}, 120-ft Truesight, 1 hour).{extra}")

    def _w5_resolve_aura_of_life(self: WorldSession, caster: Unit, units: dict[str, Unit]) -> None:
        """Aura of Life (p. 111): Conc 10m 30-ft Emanation (Necrotic Res, HP-max protection, 0-HP -> 1 HP)."""
        rank = spend_l4_l6_slot(caster, 4)
        if hasattr(self, "_w4_end_concentration"):
            self._w4_end_concentration(caster)
        caster.concentrating_ability = "aura_of_life"
        caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
        caster.concentration_target_ids = [caster.id]
        revived: list[str] = []
        for unit in units.values():
            if unit.dead:
                continue
            _apply_world_status(
                caster, unit, "aura_of_life", ["aura_of_life"],
                rounds=TEN_MINUTES_ROUNDS, concentration=True, slot=rank,
            )
            if unit.hp == 0:
                unit.hp = 1
                recover_consciousness(unit)
                self._w5_sync_hp(unit)
                revived.append(unit.name)
        extra = f" Revived from 0 HP: {', '.join(revived)}." if revived else ""
        self._note_learned(
            f"{caster.name} radiates Aura of Life (L{rank}, 10 min): party gains Necrotic Resistance and Hit Point maximum protection.{extra}"
        )

    # ------------------------------------------------------------------
    # O(1) duration ticking for W5 L4–L6 exploration effects
    # ------------------------------------------------------------------

    def _w5_l4_l6_tick_effects(self: WorldSession, rounds: int) -> None:
        """Decrement and expire timed L4–L6 exploration effects when world time advances."""
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        for unit in self._resource_units().values():
            # Heroes' Feast 24h expiry (restore temporary HP max increase).
            if feast_expired(unit, new_round):
                end_feast_hp(unit)
                remove_status(unit, spell="heroes_feast")
                self._w5_sync_hp(unit)
                self._note_learned(f"Heroes' Feast fades from {unit.name}.")
            if age_held_globe(unit, rounds):
                self._note_learned(f"{unit.name} sets the Freezing Sphere globe down, and it bursts behind the party.")
            # Timed buffs: death_ward, freedom_of_movement, true_seeing
            for sp in ("death_ward", "freedom_of_movement", "true_seeing"):
                meta = unit.spell_modifiers.get(sp)
                if isinstance(meta, dict) and int(meta.get("expires_round", 0)) <= new_round:
                    unit.spell_modifiers.pop(sp, None)
                    remove_status(unit, spell=sp)
                    unit.conditions = [c for c in unit.conditions if c != sp]
                    unit.timed_conditions.pop(sp, None)
                    if sp == "true_seeing":
                        unit.senses = [s for s in unit.senses if s != "truesight_120"]
        for key in ("arcane_eye", "tree_stride"):
            row = self.equipment_state.get(key)
            if isinstance(row, dict) and int(row.get("expires_round", 0)) <= new_round:
                self.equipment_state.pop(key, None)
        from adventure.world_spells_l4_l6 import run_tick_effects
        run_tick_effects(self, rounds)
        from adventure.world_spells_l7_l9 import tick_effects as tick_l7_l9_effects
        tick_l7_l9_effects(self, rounds)
