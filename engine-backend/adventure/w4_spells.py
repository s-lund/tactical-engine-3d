"""Exploration consumers for the 7 W4 utility spells in WorldSession.

Canonical rules: Spell Descriptions (Light p. 144, Dancing Lights p. 121,
Detect Magic p. 123, Speak with Animals p. 164, Mage Hand p. 145, Knock p. 143,
Find Traps p. 131), Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept
(p. 78), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView
from adventure.w4_divination_world import W4DivinationWorld
from adventure.w4_survival_world import W4SurvivalWorld
from adventure.w4_wards_world import W4WardsWorld
from adventure.w4_social_world import W4SocialWorld
from adventure.w4_illusion_world import W4IllusionWorld
from adventure.w5_l3_world import W5L3SpellsWorld
from adventure.w5_l4_l6_world import W5L4L6SpellsWorld
from srd.c5_slots import available_ranks
from srd.feature_rules import incapacitated
from srd.magic_initiate import free_cast_available, free_use_key_for_spell
from srd.status import remove_status, sync_status
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    is_dancing_lights_active,
    is_detect_magic_active,
    is_light_active,
    is_speak_with_animals_active,
    item_magic_aura,
    spell_school,
    unit_ability_ids_readonly as granted_ability_ids_for,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_status(caster, target, spell: str, conditions: list[str], *, rounds: int, concentration: bool = False, slot: int = 0) -> None:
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


class W4SpellsWorld(W4DivinationWorld, W4SurvivalWorld, W4WardsWorld, W4SocialWorld, W4IllusionWorld, W5L3SpellsWorld, W5L4L6SpellsWorld):
    def _w4_caster_eligible(self: WorldSession, unit) -> bool:
        from srd.w7_equipment import unit_untrained_armor
        return bool(
            unit is not None
            and unit.hp > 0
            and not unit.dead
            and not incapacitated(unit)
            and not unit.wild_shape_backup
            and "magic_jar_soul" not in unit.conditions
            and not unit_untrained_armor(unit)
        )

    def _w4_end_concentration(self: WorldSession, caster) -> None:
        if not caster.concentrating_ability:
            return
        if caster.concentrating_ability == "mislead":
            from adventure.world_spells_l4_l6.mislead import dismiss_mislead
            dismiss_mislead(self, caster)
        if caster.concentrating_ability == "move_earth":
            caster.spell_modifiers.pop("move_earth", None)
        units = self._resource_units()
        for other in units.values():
            other.status_sources = [
                e
                for e in other.status_sources
                if not (e.get("source") == caster.id and e.get("concentration"))
            ]
            sync_status(other)
        # Match Unit's string field so a snapshot taken after dismissal reloads.
        caster.concentrating_ability = ""
        caster.concentration_rounds_left = 0
        caster.concentration_target_ids = []
        caster.area_effects = [a for a in caster.area_effects if a.meta.get("non_concentration")]
        if hasattr(self, "_w4_clear_social_concentration_for"):
            self._w4_clear_social_concentration_for(caster.id)
        if hasattr(self, "_w4_clear_illusion_concentration_for"):
            self._w4_clear_illusion_concentration_for(caster.id)

    def _w4_spend_slot_or_free(self: WorldSession, caster, spell_id: str, min_level: int) -> str:
        """Spend Magic Initiate free cast (at L1) or lowest available slot >= min_level."""
        if min_level == 1 and free_cast_available(caster, spell_id):
            key = free_use_key_for_spell(caster, spell_id)
            if key:
                caster.feature_uses[key] = max(0, caster.feature_uses.get(key, 0) - 1)
                return "Magic Initiate free cast"
        ranks = available_ranks(caster, min_level, ability_id=spell_id)
        if not ranks:
            raise ValueError(f"{caster.name} has no level {min_level}+ spell slot remaining.")
        rank = ranks[0]
        from srd.epic_boons import spend_cast_spell_slot
        rng = getattr(self, "rng", None) or getattr(getattr(self, "dice", None), "rng", None)
        if rng is None:
            import random
            rng = random.Random()
        recalled = spend_cast_spell_slot(
            caster, rank, rng,
            log_fn=(self._note_learned if hasattr(self, "_note_learned") else None),
        )
        return f"L{rank} slot (recalled)" if recalled else f"L{rank} slot"

    def _w4_slot_status(self: WorldSession, caster, spell_id: str, min_level: int) -> tuple[bool, str | None, str]:
        if min_level == 1 and free_cast_available(caster, spell_id):
            return True, None, "free use"
        ranks = available_ranks(caster, min_level, ability_id=spell_id)
        if ranks:
            return True, None, f"L{ranks[0]} slot"
        return False, f"No level {min_level}+ spell slots remaining.", f"L{min_level} slot"

    # ------------------------------------------------------------------
    # Action list builders (split by context per accepted A4 layout)
    # ------------------------------------------------------------------

    def _w4_light_actions(self: WorldSession) -> list[WorldActionView]:
        """Light & Dancing Lights inside the 'Light and supplies' drawer (explore only)."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            granted = granted_ability_ids_for(caster)
            eligible = self._w4_caster_eligible(caster)
            from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
            reason = (
                None
                if eligible
                else (UNTRAINED_ARMOR_CAST_REASON if unit_untrained_armor(caster) else "This hero cannot cast spells now.")
            )
            if "light" in granted:
                if is_light_active(caster):
                    rows.append(
                        WorldActionView(
                            id=f"spell-light:end:{caster.id}",
                            label=f"Dismiss Light ({caster.name})",
                            verb="light",
                            enabled=eligible,
                            reason=reason,
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-light:cast:{caster.id}",
                            label=f"Cast Light ({caster.name}, 1 hr, hands free)",
                            verb="light",
                            enabled=eligible,
                            reason=reason,
                        )
                    )
            if "dancing_lights" in granted:
                if is_dancing_lights_active(caster):
                    rows.append(
                        WorldActionView(
                            id=f"spell-dlights:end:{caster.id}",
                            label=f"Dismiss Dancing Lights ({caster.name})",
                            verb="light",
                            enabled=eligible,
                            reason=reason,
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-dlights:cast:{caster.id}",
                            label=f"Cast Dancing Lights ({caster.name}, 1 min, Conc)",
                            verb="light",
                            enabled=eligible,
                            reason=reason,
                        )
                    )
            # Prestidigitation (p. 154) & Druidcraft (p. 126) Fire Play: light or snuff a held Torch.
            from srd.carried_light import held, quantity

            for cantrip_id, cantrip_label in (
                ("prestidigitation", "Prestidigitation"),
                ("druidcraft", "Druidcraft"),
            ):
                if cantrip_id not in granted:
                    continue
                for bearer_slot in self.party_slots:
                    rec = bearer_slot.record
                    if (
                        rec is None
                        or self.party_hp[bearer_slot.id][0] <= 0
                        or quantity(rec, "torch") <= 0
                        or "torch" not in held(rec)
                    ):
                        continue
                    lit_item = rec.light_state.get("lit")
                    if lit_item == "torch":
                        rows.append(
                            WorldActionView(
                                id=f"spell-fireplay:snuff:{cantrip_id}:{caster.id}:{bearer_slot.id}",
                                label=f"Snuff {bearer_slot.name}'s Torch with {cantrip_label} ({caster.name})",
                                verb="light",
                                enabled=eligible,
                                reason=reason,
                            )
                        )
                    elif not lit_item:
                        rows.append(
                            WorldActionView(
                                id=f"spell-fireplay:ignite:{cantrip_id}:{caster.id}:{bearer_slot.id}",
                                label=f"Light {bearer_slot.name}'s Torch with {cantrip_label} ({caster.name}, no tinderbox)",
                                verb="light",
                                enabled=eligible,
                                reason=reason,
                            )
                        )
        rows.extend(self._w4_batch_b_light_actions())
        rows.extend(self._w4_batch_e_light_actions())
        return rows

    def _w4_container_actions(self: WorldSession, container) -> list[WorldActionView]:
        """Inline Mage Hand (unlocked containers) & Knock (locked containers)."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        # Mage Hand: SRD 5.2 p. 145 — open an UNLOCKED container from 30 ft away.
        if not container.locked and any(s.method == "open" for s in container.solutions):
            for slot in self.party_slots:
                caster = units.get(slot.id)
                if caster is None or not self._w4_caster_eligible(caster):
                    continue
                if "mage_hand" in granted_ability_ids_for(caster):
                    trapped = bool(
                        container.trap_damage
                        and container.id not in self.equipment_state["traps"]
                    )
                    note = (
                        " — 30 ft range; safely springs trap"
                        if trapped
                        else " — 30 ft range"
                    )
                    rows.append(
                        WorldActionView(
                            id=f"spell-mage-hand:open:{caster.id}:{container.id}",
                            label=f"Open with Mage Hand ({caster.name}){note}",
                            verb="open",
                            enabled=True,
                        )
                    )
                    break  # Cantrip has no slot cost; one clean button per unlocked container.
            # Unseen Servant: SRD 5.2 p. 171 — open an UNLOCKED container from up to 60 ft away (30 lb cap).
            for slot in self.party_slots:
                caster = units.get(slot.id)
                if caster is None or not self._w4_caster_eligible(caster):
                    continue
                if caster.timed_conditions.get("unseen_servant_explore", 0) > 0:
                    trapped = bool(
                        container.trap_damage
                        and container.id not in self.equipment_state["traps"]
                    )
                    note = (
                        " — 60 ft range; safely springs trap"
                        if trapped
                        else " — 60 ft range"
                    )
                    rows.append(
                        WorldActionView(
                            id=f"spell-unseen-servant:open:{caster.id}:{container.id}",
                            label=f"Open with Unseen Servant ({caster.name}){note}",
                            verb="open",
                            enabled=True,
                        )
                    )
                    break
        # Knock: SRD 5.2 p. 143 — unlock a LOCKED container with a 300-ft audible knock.
        if container.locked:
            for slot in self.party_slots:
                caster = units.get(slot.id)
                if caster is None or not self._w4_caster_eligible(caster):
                    continue
                if "knock" not in granted_ability_ids_for(caster):
                    continue
                ok, reason, cost_label = self._w4_slot_status(caster, "knock", 2)
                noise = (
                    " — loud knock audible 300 ft away; alerts Kessel"
                    if container.noise_encounters
                    else " — loud knock audible 300 ft away"
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-knock:container:{caster.id}:{container.id}",
                        label=f"Unlock with Knock ({caster.name}, {cost_label}){noise}",
                        verb="open",
                        enabled=ok,
                        reason=reason,
                    )
                )
        return rows

    def _w4_obstacle_actions(self: WorldSession, obstacle) -> list[WorldActionView]:
        """Inline Knock on jammed/stuck authored obstacles (e.g. Drowned Mill sluice gate)."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        if obstacle.id != "obstacle.sluice":
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None or not self._w4_caster_eligible(caster):
                continue
            if "knock" not in granted_ability_ids_for(caster):
                continue
            ok, reason, cost_label = self._w4_slot_status(caster, "knock", 2)
            rows.append(
                WorldActionView(
                    id=f"spell-knock:obstacle:{caster.id}:{obstacle.id}",
                    label=(
                        f"Unstick sluice gate with Knock ({caster.name}, {cost_label}) "
                        "— loud knock audible 300 ft away; alerts Kessel"
                    ),
                    verb="solve",
                    enabled=ok,
                    reason=reason,
                )
            )
        return rows

    def _w4_utility_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        """Detect Magic, Speak with Animals (slot & 10-min Ritual), and Find Traps."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            granted = granted_ability_ids_for(caster)
            eligible = self._w4_caster_eligible(caster)
            from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
            elig_reason = (
                None
                if eligible
                else (UNTRAINED_ARMOR_CAST_REASON if unit_untrained_armor(caster) else "This hero cannot cast spells now.")
            )

            # Detect Magic (L1 slot if prepared, + 10-min Ritual if prepared or Wizard Ritual Adept)
            if "detect_magic" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "detect_magic", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-magic:slot:{caster.id}",
                        label=f"Cast Detect Magic ({caster.name}, {cost_label}, Conc 10 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "detect_magic", slot.record):
                prefix = "Ritual" if "detect_magic" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-magic:ritual:{caster.id}",
                        label=f"{prefix}: Detect Magic ({caster.name}, 10 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # Speak with Animals (L1 slot & 10-min Ritual)
            if "speak_with_animals" in granted:
                if is_speak_with_animals_active(caster):
                    rows.append(
                        WorldActionView(
                            id=f"spell-speak-animals:active:{caster.id}",
                            label=f"Speak with Animals ({caster.name})",
                            verb="utility_spell",
                            enabled=False,
                            reason="Already active (10-minute duration).",
                        )
                    )
                else:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "speak_with_animals", 1)
                    rows.append(
                        WorldActionView(
                            id=f"spell-speak-animals:slot:{caster.id}",
                            label=f"Cast Speak with Animals ({caster.name}, {cost_label}, 10 min)",
                            verb="utility_spell",
                            enabled=eligible and ok,
                            reason=elig_reason or slot_reason,
                        )
                    )
                    rows.append(
                        WorldActionView(
                            id=f"spell-speak-animals:ritual:{caster.id}",
                            label=f"Ritual: Speak with Animals ({caster.name}, 10 min, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )

            # Find Traps (L2 slot)
            if "find_traps" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "find_traps", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-find-traps:slot:{caster.id}",
                        label=f"Cast Find Traps ({caster.name}, {cost_label})",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )

            # Thaumaturgy: Booming Voice (p. 169, 1 min, Advantage on Intimidation checks)
            if "thaumaturgy" in granted:
                if "thaumaturgy" in caster.conditions:
                    rows.append(
                        WorldActionView(
                            id=f"spell-thaumaturgy:active:{caster.id}",
                            label=f"Thaumaturgy: Booming Voice ({caster.name})",
                            verb="utility_spell",
                            enabled=False,
                            reason="Booming Voice is already active (1-minute duration).",
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-thaumaturgy:voice:{caster.id}",
                            label=f"Cast Thaumaturgy: Booming Voice ({caster.name}, 1 min, Intimidation Adv)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )

            # Druidcraft: Weather Sensor (p. 126, 24-hour forecast)
            if "druidcraft" in granted:
                rows.append(
                    WorldActionView(
                        id=f"spell-druidcraft:weather:{caster.id}",
                        label=f"Cast Druidcraft: Weather Sensor ({caster.name}, 24-hr forecast)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # Prestidigitation: Clean / Sensory Trick (p. 154)
            if "prestidigitation" in granted:
                rows.append(
                    WorldActionView(
                        id=f"spell-prestidigitation:trick:{caster.id}",
                        label=f"Cast Prestidigitation: Sensory Trick ({caster.name})",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # Barbarian Level 3: Primal Knowledge exploration Rage (pp. 28–29)
            if caster.class_kit == "barbarian" and caster.class_level >= 3:
                from srd.barbarian import exploration_rage_reason, raging

                if raging(caster):
                    mins = max(1, (caster.feature_uses.get("rage_rounds_left", 0) + 9) // 10)
                    rows.append(
                        WorldActionView(
                            id=f"primal-knowledge:end:{caster.id}",
                            label=f"End Primal Knowledge Rage ({caster.name}, {mins} min left)",
                            verb="utility_spell",
                            enabled=True,
                            reason=None,
                        )
                    )
                else:
                    rage_reason = exploration_rage_reason(caster)
                    uses_left = caster.feature_uses.get("rage", 0)
                    rows.append(
                        WorldActionView(
                            id=f"primal-knowledge:start:{caster.id}",
                            label=(
                                f"Channel Primal Knowledge — Rage ({caster.name}, "
                                f"{uses_left} use{'s' if uses_left != 1 else ''} left, 10 min)"
                            ),
                            verb="utility_spell",
                            enabled=rage_reason is None,
                            reason=rage_reason,
                        )
                    )

            # Goodberry (L1 Druid/Ranger, SRD p. 137): 10 berries for 24h
            if "goodberry" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "goodberry", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-goodberry:cast:{caster.id}",
                        label=f"Cast Goodberry ({caster.name}, {cost_label}, 10 berries for 24 hr)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )

            # Wild Companion (Druid L2+, SRD p. 43): Fey Owl familiar, no GP, until Long Rest
            if "wild_companion" in granted:
                ws_left = caster.feature_uses.get("wild_shape", 0)
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "find_familiar", 1)
                if ws_left > 0:
                    rows.append(
                        WorldActionView(
                            id=f"spell-wild-companion:ws:{caster.id}",
                            label=f"Wild Companion: Fey Owl ({caster.name}, Wild Shape — {ws_left} left, 0 gp)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )
                elif ok_slot:
                    rows.append(
                        WorldActionView(
                            id=f"spell-wild-companion:slot:{caster.id}",
                            label=f"Wild Companion: Fey Owl ({caster.name}, {cost_label}, 0 gp)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-wild-companion:ws:{caster.id}",
                            label=f"Wild Companion: Fey Owl ({caster.name})",
                            verb="utility_spell",
                            enabled=False,
                            reason=elig_reason or "No Wild Shape uses or spell slots remaining.",
                        )
                    )

            # Find Familiar (Wizard L1 / Ritual Adept, SRD p. 130): 1 hr or 70-min Ritual, 10 gp incense
            from srd.wave_d2 import FIND_FAMILIAR_INCENSE_GP

            has_ff_prep = "find_familiar" in granted
            has_ff_ritual = can_cast_ritual(caster, "find_familiar", slot.record)
            if has_ff_prep or has_ff_ritual:
                gold_ok = self.currency >= FIND_FAMILIAR_INCENSE_GP
                gold_reason = None if gold_ok else f"Requires {FIND_FAMILIAR_INCENSE_GP} gp of burning incense."
                if has_ff_ritual:
                    prefix = "Ritual" if has_ff_prep else "Ritual Adept"
                    for ctype, clabel in (("fey", "Fey"), ("celestial", "Celestial"), ("fiend", "Fiend")):
                        rows.append(
                            WorldActionView(
                                id=f"spell-find-familiar:ritual:{ctype}:{caster.id}",
                                label=f"{prefix}: Find Familiar — {clabel} Owl ({caster.name}, 70 min, {FIND_FAMILIAR_INCENSE_GP} gp)",
                                verb="utility_spell",
                                enabled=eligible and gold_ok,
                                reason=elig_reason or gold_reason,
                            )
                        )
                elif has_ff_prep:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "find_familiar", 1)
                    rows.append(
                        WorldActionView(
                            id=f"spell-find-familiar:slot:fey:{caster.id}",
                            label=f"Cast Find Familiar — Fey Owl ({caster.name}, {cost_label}, 1 hr, {FIND_FAMILIAR_INCENSE_GP} gp)",
                            verb="utility_spell",
                            enabled=eligible and ok and gold_ok,
                            reason=elig_reason or gold_reason or slot_reason,
                        )
                    )

            # Dismiss / Reappear familiar in exploration
            fstate = caster.familiar_state or {}
            if fstate.get("active"):
                if fstate.get("dismissed"):
                    rows.append(
                        WorldActionView(
                            id=f"spell-familiar-toggle:reappear:{caster.id}",
                            label=f"Summon {caster.name}'s Owl Familiar back",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-familiar-toggle:dismiss:{caster.id}",
                            label=f"Dismiss {caster.name}'s Owl Familiar to pocket dimension",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )

            # Unseen Servant (Bard/Wizard L1, SRD p. 171): Action or 10-min Ritual, 1 hr
            if "unseen_servant" in granted:
                if caster.timed_conditions.get("unseen_servant_explore", 0) > 0:
                    mins = max(1, (caster.timed_conditions["unseen_servant_explore"] + 9) // 10)
                    rows.append(
                        WorldActionView(
                            id=f"spell-unseen-servant:dismiss:{caster.id}",
                            label=f"Dismiss Unseen Servant ({caster.name}, {mins} min left)",
                            verb="utility_spell",
                            enabled=True,
                        )
                    )
                else:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "unseen_servant", 1)
                    rows.append(
                        WorldActionView(
                            id=f"spell-unseen-servant:slot:{caster.id}",
                            label=f"Cast Unseen Servant ({caster.name}, {cost_label}, 1 hr)",
                            verb="utility_spell",
                            enabled=eligible and ok,
                            reason=elig_reason or slot_reason,
                        )
                    )
            if (
                can_cast_ritual(caster, "unseen_servant", slot.record)
                and caster.timed_conditions.get("unseen_servant_explore", 0) <= 0
            ):
                prefix = "Ritual" if "unseen_servant" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-unseen-servant:ritual:{caster.id}",
                        label=f"{prefix}: Unseen Servant ({caster.name}, 10 min, 1 hr, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

        # Goodberry eating for any injured conscious hero whenever any party member holds berries
        berry_holders = [
            (slot.id, units[slot.id].feature_uses.get("goodberries", 0))
            for slot in self.party_slots
            if slot.id in units and units[slot.id].feature_uses.get("goodberries", 0) > 0
        ]
        total_berries = sum(qty for _, qty in berry_holders)
        if total_berries > 0:
            for slot in self.party_slots:
                hero = units.get(slot.id)
                if hero is None or hero.hp <= 0 or hero.dead or hero.hp >= hero.hp_max:
                    continue
                if "healing_blocked" in hero.conditions:
                    continue
                rows.append(
                    WorldActionView(
                        id=f"spell-eat-goodberry:{hero.id}",
                        label=f"Eat Goodberry ({hero.name}, +1 HP — {hero.hp}/{hero.hp_max}; {total_berries} left)",
                        verb="utility_spell",
                        enabled=True,
                    )
                )

        # Feather Fall exploration pit-guard toggle (when any hero knows feather_fall)
        if any(
            slot.id in units and "feather_fall" in granted_ability_ids_for(units[slot.id])
            for slot in self.party_slots
        ):
            off = "flag.feather_fall_off" in self.flags
            rows.append(
                WorldActionView(
                    id="spell-feather-fall-guard:toggle",
                    label=(
                        "Feather Fall pit reaction: OFF (click to enable)"
                        if off
                        else "Feather Fall pit reaction: READY (click to disable)"
                    ),
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.extend(self._w4_batch_a_drawer_actions())
        rows.extend(self._w4_batch_b_drawer_actions())
        rows.extend(self._w4_batch_c_drawer_actions())
        rows.extend(self._w4_batch_d_drawer_actions())
        rows.extend(self._w4_batch_e_drawer_actions())
        rows.extend(self._w5_l3_drawer_actions())
        rows.extend(self._w5_l4_l6_utility_actions())
        if hasattr(self, "_w4_subtle_spell_actions"):
            rows.extend(self._w4_subtle_spell_actions())
        rows.extend(self._w4_prompt_actions())
        return rows

    def _w4_emit_spell_action_reactions(self: WorldSession, action_id: str) -> None:
        """Emit declared visible_casting / sound / lighting / disguise / theft reactions for completed casts."""
        if not hasattr(self, "_w4_finish_cast_reactions"):
            return
        if (
            action_id == "spell-prompt:cancel"
            or ":prompt:" in action_id
            or ":dismiss:" in action_id
            or ":end:" in action_id
            or ":cover:" in action_id
            or ":uncover:" in action_id
            or ":toggle" in action_id
            or action_id.startswith((
                "spell-plant-cross:",
                "spell-subtle:",
                "spell-familiar-toggle:",
                "primal-knowledge:",
                "spell-silent-image:move:",
            ))
        ):
            return
        if action_id.startswith("spell-eat-goodberry:"):
            self._clear_authored_conditions_on("magical_healing")
            return
        if action_id.startswith("spell-wind-walk:"):
            return  # A form change is no casting.
        units = self._resource_units()
        parts = action_id.split(":")
        if action_id.startswith("spell-magic-jar:"):
            if parts[1] == "dispel":
                self._w4_finish_cast_reactions(units.get(parts[3]), "dispel_magic")
            return  # Projecting the soul is no casting.
        caster = next((units[p] for p in parts[1:] if p in units), None)
        head = parts[0]
        if action_id.startswith("spell-w5:mislead:"):
            if parts[3] == "cast":
                self._w4_finish_cast_reactions(caster, "mislead")
            return
        if action_id.startswith("spell-w5:wind_walk:"):
            if parts[3] == "cast":
                self._w4_finish_cast_reactions(caster, "wind_walk")
            return
        if action_id.startswith("spell-w5:magic_jar:"):
            if parts[3] == "cast":
                self._w4_finish_cast_reactions(caster, "magic_jar")
            return
        if action_id.startswith("spell-w5:move_earth:"):
            if parts[3] == "cast":
                self._w4_finish_cast_reactions(caster, "move_earth")
            return
        if caster is not None and "mislead_state" in self.equipment_state:
            from adventure.world_spells_l4_l6.mislead import on_other_cast
            on_other_cast(self, caster)
        spell_map = {
            "spell-light": ("light", False, True, False),
            "spell-dlights": ("dancing_lights", False, True, False),
            "spell-continual-flame": ("continual_flame", False, True, False),
            "spell-knock": ("knock", True, False, False),
            "spell-mage-hand": ("mage_hand", False, False, False),
            "spell-thaumaturgy": ("thaumaturgy", True, False, False),
            "spell-detect-magic": ("detect_magic", False, False, False),
            "spell-speak-animals": ("speak_with_animals", False, False, False),
            "spell-find-traps": ("find_traps", False, False, False),
            "spell-druidcraft": ("druidcraft", False, False, False),
            "spell-prestidigitation": ("prestidigitation", False, False, False),
            "spell-goodberry": ("goodberry", False, False, False),
            "spell-wild-companion": ("find_familiar", False, False, False),
            "spell-find-familiar": ("find_familiar", False, False, False),
            "spell-unseen-servant": ("unseen_servant", False, False, False),
            "spell-disguise-self-cast": ("disguise_self", False, False, False),
            "spell-alter-self-cast": ("alter_self", False, False, False),
            "spell-silent-image-cast": ("silent_image", False, False, False),
            "spell-detect-evil-good": ("detect_evil_and_good", False, False, False),
            "spell-detect-poison": ("detect_poison_and_disease", False, False, False),
            "spell-comprehend-languages": ("comprehend_languages", False, False, False),
            "spell-identify-cast": ("identify", False, False, False),
            "spell-augury-cast": ("augury", False, False, False),
            "spell-locate-object-cast": ("locate_object", False, False, False),
            "spell-locate-nature-cast": ("locate_animals_or_plants", False, False, False),
            "spell-mending-cast": ("mending", False, False, False),
            "spell-create-water-cast": ("create_or_destroy_water", False, False, False),
            "spell-purify-food": ("purify_food_and_drink", False, False, False),
            "spell-floating-disk": ("floating_disk", False, False, False),
            "spell-gentle-repose": ("gentle_repose", False, False, False),
            "spell-rope-trick": ("rope_trick", False, False, False),
            "spell-alarm-cast": ("alarm", False, False, False),
            "spell-arcane-lock-cast": ("arcane_lock", False, False, False),
            "spell-magic-aura-cast": ("arcanists_magic_aura", False, False, False),
            "spell-magic-mouth-cast": ("magic_mouth", False, False, False),
            "spell-message-cast": ("message", False, False, False),
            "spell-illusory-script-cast": ("illusory_script", False, False, False),
            "spell-detect-thoughts": ("detect_thoughts", False, False, False),
            "spell-enthrall": ("enthrall", False, False, False),
            "spell-zone-of-truth": ("zone_of_truth", False, False, False),
            "spell-animal-messenger-cast": ("animal_messenger", False, False, False),
        }
        if head == "spell-fireplay" and len(parts) >= 4:
            spell_id = parts[2]
            caster = units.get(parts[3])
            self._w4_finish_cast_reactions(caster, spell_id, light=True)
            return
        if head == "spell-elementalism" and len(parts) >= 3 and parts[1] == "ignite":
            caster = units.get(parts[2])
            self._w4_finish_cast_reactions(caster, "elementalism", light=True)
            return
        if head == "spell-elementalism-cast" and len(parts) >= 3:
            mode_id = parts[2]
            self._w4_finish_cast_reactions(caster, "elementalism", light=(mode_id == "fire"))
            return
        if head == "spell-minor-illusion-cast" and len(parts) >= 3:
            mode_id = parts[2]
            self._w4_finish_cast_reactions(caster, "minor_illusion", sound=(mode_id == "sound"))
            return
        mapped = spell_map.get(head)
        if mapped is not None:
            spell_id, sound, light, disguise = mapped
        elif action_id.startswith("spell-w5:transport_via_plants:"):
            spell_id, sound, light, disguise = "transport_via_plants", False, False, False
        elif action_id.startswith("spell-w5:word_of_recall:"):
            spell_id, sound, light, disguise = "word_of_recall", False, False, False
        elif head.startswith("spell-w5-"):
            spell_id = head.removeprefix("spell-w5-").replace("-", "_")
            sound, light, disguise = False, (spell_id == "daylight"), False
            if spell_id in {"heal", "mass_cure_wounds", "greater_restoration"}:
                self._clear_authored_conditions_on("magical_healing")
        else:
            spell_id = head.removeprefix("spell-").removesuffix("-cast").replace("-", "_")
            sound, light, disguise = False, False, False
        self._w4_finish_cast_reactions(caster, spell_id, sound=sound, light=light, disguise=disguise)
        if head in {"spell-knock", "spell-mage-hand"} and len(parts) >= 4 and parts[1] in {"container", "open"}:
            self._emit_reaction("theft", sub_trigger=parts[3], caster=caster, spell_id=spell_id)

    # ------------------------------------------------------------------
    # Action handlers
    # ------------------------------------------------------------------

    def _w4_spell_action(self: WorldSession, action_id: str) -> None:
        if hasattr(self, "_w4_subtle_toggle_action") and self._w4_subtle_toggle_action(action_id):
            return
        if self._w4_batch_a_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w4_batch_b_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w4_batch_c_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w4_batch_d_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w4_batch_e_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w5_l3_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        if self._w5_l4_l6_action(action_id):
            self._w4_emit_spell_action_reactions(action_id)
            return
        self._w4_core_spell_action(action_id)
        self._w4_emit_spell_action_reactions(action_id)

    def _w4_core_spell_action(self: WorldSession, action_id: str) -> None:
        units = self._resource_units()
        if action_id.startswith("spell-light:"):
            _, op, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "light" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Light right now.")
            if op == "end":
                for u in units.values():
                    remove_status(u, spell="light", source=caster.id)
                    if not any(e.get("spell") == "light" for e in u.status_sources):
                        u.conditions = [c for c in u.conditions if c != "light"]
                self._note_learned(f"{caster.name} dismisses Light.")
                return
            if op != "cast":
                raise ValueError("Invalid Light action.")
            # SRD 5.2 p. 144: casting Light again ends the previous casting.
            for u in units.values():
                remove_status(u, spell="light", source=caster.id)
                if not any(e.get("spell") == "light" for e in u.status_sources):
                    u.conditions = [c for c in u.conditions if c != "light"]
            _apply_status(caster, caster, "light", ["light"], rounds=600, slot=0)
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Light (20-ft Bright Light, 20-ft Dim Light, 1 hour, hands free)."
            )
            return

        if action_id.startswith("spell-dlights:"):
            _, op, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "dancing_lights" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Dancing Lights right now.")
            if op == "end":
                if caster.concentrating_ability == "dancing_lights":
                    self._w4_end_concentration(caster)
                remove_status(caster, spell="dancing_lights", source=caster.id)
                self._note_learned(f"{caster.name} dismisses Dancing Lights.")
                return
            if op != "cast":
                raise ValueError("Invalid Dancing Lights action.")
            self._w4_end_concentration(caster)
            caster.concentrating_ability = "dancing_lights"
            caster.concentration_rounds_left = 10
            caster.concentration_target_ids = [caster.id]
            _apply_status(
                caster,
                caster,
                "dancing_lights",
                ["dancing_lights"],
                concentration=True,
                rounds=10,
                slot=0,
            )
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Dancing Lights (10-ft Dim Light, Concentration up to 1 minute)."
            )
            return

        if action_id.startswith("spell-mage-hand:open:"):
            _, _, uid, container_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "mage_hand" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Mage Hand right now.")
            container = self.ir.container(container_id)
            if container.location != self.location_id:
                raise ValueError("That container is not here.")
            if container.id in self.opened:
                raise ValueError("Already open.")
            if (container.hidden_under or container.perception_dc) and container.id not in self.revealed_containers:
                raise ValueError("You have not found it.")
            if container.locked:
                raise ValueError("Mage Hand can only open unlocked containers.")
            trapped = bool(
                container.trap_damage
                and container.id not in self.equipment_state["traps"]
            )
            if trapped:
                self.equipment_state["traps"][container.id] = "triggered"
            if container.trap_spec is not None:
                self._trigger_typed_trap(container.trap_spec, remote_safe=True)
            self.opened.add(container.id)
            self._cache_reward(container)
            for item_id in container.contents:
                if item_id.startswith("clue."):
                    self._examine(item_id)
                elif item_id.startswith("item."):
                    self._grant_item(item_id)
            self._elapse(1)
            if trapped:
                self._note_learned(
                    f"{caster.name} opens the container with Mage Hand from 30 feet away; "
                    "the spring blade snaps harmlessly into empty air."
                )
            else:
                self._note_learned(
                    f"{caster.name} opens the container with Mage Hand from 30 feet away."
                )
            return

        if action_id.startswith("spell-knock:container:"):
            _, _, uid, container_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "knock" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Knock right now.")
            container = self.ir.container(container_id)
            if container.location != self.location_id:
                raise ValueError("That container is not here.")
            if container.id in self.opened:
                raise ValueError("Already open.")
            if (container.hidden_under or container.perception_dc) and container.id not in self.revealed_containers:
                raise ValueError("You have not found it.")
            if not container.locked:
                raise ValueError("That container is not locked.")
            cost_note = self._w4_spend_slot_or_free(caster, "knock", 2)
            # SRD 5.2 p. 143: loud knock audible up to 300 feet away.
            if container.noise_flag:
                self._set_flag(container.noise_flag)
            for encounter_id in container.noise_encounters:
                self.equipment_state["alerted"][encounter_id] = True
            self._cache_trap(container)
            avoided_trap_note = ""
            if container.trap_spec is not None:
                from srd.traps import SRD_TRAPS
                spec = SRD_TRAPS[container.trap_spec.kind]
                if spec.knock_avoids:
                    avoided_trap_note = f" Knock opens the lock without triggering {container.trap_spec.label or spec.name}."
                else:
                    self._trigger_typed_trap(container.trap_spec, handler=caster)
            if self.quest_failed:
                return
            self.opened.add(container.id)
            self._cache_reward(container)
            for item_id in container.contents:
                if item_id.startswith("clue."):
                    self._examine(item_id)
                elif item_id.startswith("item."):
                    self._grant_item(item_id)
            self._elapse(1)
            alert_note = (
                " The loud knock echoes 300 feet through the mill — Kessel is alerted."
                if container.noise_encounters
                else " A loud knock rings out, audible 300 feet away."
            )
            self._note_learned(
                f"{caster.name} casts Knock ({cost_note}): the lock springs open.{avoided_trap_note}{alert_note}"
            )
            return

        if action_id.startswith("spell-knock:obstacle:"):
            _, _, uid, obstacle_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "knock" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Knock right now.")
            obstacle = self.ir.obstacle(obstacle_id)
            if obstacle.location != self.location_id:
                raise ValueError("That obstacle is not here.")
            if obstacle.id in self.open_obstacles:
                raise ValueError("Already open.")
            if obstacle.id != "obstacle.sluice":
                raise ValueError("Knock cannot open that obstacle.")
            cost_note = self._w4_spend_slot_or_free(caster, "knock", 2)
            # SRD 5.2 p. 143: loud knock audible up to 300 feet away alerts Kessel in the mill.
            if self._is_mill():
                self.equipment_state["alerted"]["encounter.kessel"] = True
            self.open_obstacles.add(obstacle.id)
            self._apply_effects(obstacle.on_open)
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Knock ({cost_note}): a booming knock echoes 300 feet "
                "down the mill — the jammed sluice gate unsticks and water runs west, alerting Kessel."
            )
            return

        if action_id.startswith("spell-detect-magic:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Detect Magic right now.")
            if mode == "slot":
                if "detect_magic" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Detect Magic prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "detect_magic", 1)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "detect_magic", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Detect Magic as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Detect Magic mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Detect Magic completes.")
                return
            self._w4_end_concentration(caster)
            caster.concentrating_ability = "detect_magic"
            caster.concentration_rounds_left = 100
            caster.concentration_target_ids = [caster.id]
            _apply_status(
                caster,
                caster,
                "detect_magic",
                ["detect_magic"],
                concentration=True,
                rounds=100,
                slot=1,
            )
            findings = self._w4_detect_magic_scan()
            if findings:
                self._note_learned(
                    f"{caster.name} casts Detect Magic ({cost_note}): " + " ".join(findings)
                )
            else:
                self._note_learned(
                    f"{caster.name} casts Detect Magic ({cost_note}): "
                    "No magical auras are detected within 30 feet."
                )
            return

        if action_id.startswith("spell-speak-animals:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "speak_with_animals" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Speak with Animals right now.")
            if mode == "slot":
                cost_note = self._w4_spend_slot_or_free(caster, "speak_with_animals", 1)
                elapsed = 1
            elif mode == "ritual":
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Speak with Animals mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Speak with Animals completes.")
                return
            _apply_status(
                caster,
                caster,
                "speak_with_animals",
                ["speak_with_animals"],
                rounds=100,
                slot=1,
            )
            hint = self._w4_nearby_beast_hint()
            self._note_learned(
                f"{caster.name} casts Speak with Animals ({cost_note}, 10 minutes). {hint}"
            )
            return

        if action_id.startswith("spell-find-traps:slot:"):
            uid = action_id.removeprefix("spell-find-traps:slot:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "find_traps" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Find Traps right now.")
            cost_note = self._w4_spend_slot_or_free(caster, "find_traps", 2)
            self._elapse(1)
            report = self._w4_find_traps_scan()
            self._note_learned(f"{caster.name} casts Find Traps ({cost_note}): {report}")
            return

        if action_id.startswith("spell-fireplay:"):
            _, op, cantrip_id, caster_id, bearer_id = action_id.split(":", 4)
            caster = units.get(caster_id)
            if (
                cantrip_id not in {"prestidigitation", "druidcraft"}
                or not self._w4_caster_eligible(caster)
                or cantrip_id not in granted_ability_ids_for(caster)
            ):
                raise ValueError("That hero cannot cast Fire Play right now.")
            slot = next((s for s in self.party_slots if s.id == bearer_id and s.record), None)
            if slot is None or self.party_hp[slot.id][0] <= 0:
                raise ValueError("A conscious torch bearer is required.")
            from srd.carried_light import held, quantity

            rec = slot.record
            if quantity(rec, "torch") <= 0 or "torch" not in held(rec):
                raise ValueError("That hero must hold a Torch in hand first.")
            label = "Prestidigitation" if cantrip_id == "prestidigitation" else "Druidcraft"
            if op == "ignite":
                if rec.light_state.get("lit"):
                    raise ValueError("Extinguish the current light first.")
                fuel = rec.light_state.setdefault("fuel", {})
                if not fuel.get("torch", 0):
                    fuel["torch"] = 600
                rec.light_state["lit"] = "torch"
                self._elapse(1)
                self._sync_lights(refresh_stats=True)
                self._note_learned(
                    f"{caster.name} casts {label} (Fire Play) and lights {slot.name}'s Torch without a tinderbox."
                )
                return
            if op == "snuff":
                if rec.light_state.get("lit") != "torch":
                    raise ValueError("That Torch is not burning.")
                rec.light_state.pop("lit", None)
                self._elapse(1)
                self._sync_lights(refresh_stats=True)
                self._note_learned(
                    f"{caster.name} casts {label} (Fire Play) and snuffs out {slot.name}'s Torch."
                )
                return
            raise ValueError("Invalid Fire Play action.")

        if action_id.startswith("spell-thaumaturgy:voice:"):
            uid = action_id.removeprefix("spell-thaumaturgy:voice:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "thaumaturgy" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Thaumaturgy right now.")
            _apply_status(
                caster,
                caster,
                "thaumaturgy",
                ["thaumaturgy"],
                rounds=10,
                slot=0,
            )
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Thaumaturgy (Booming Voice): their voice echoes like thunder, "
                "granting Advantage on Charisma (Intimidation) checks for 1 minute."
            )
            return

        if action_id.startswith("spell-druidcraft:weather:"):
            uid = action_id.removeprefix("spell-druidcraft:weather:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "druidcraft" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Druidcraft right now.")
            self._elapse(1)
            forecast = self._w4_weather_forecast()
            self._note_learned(f"{caster.name} casts Druidcraft (Weather Sensor): {forecast}")
            return

        if action_id.startswith("spell-prestidigitation:trick:"):
            uid = action_id.removeprefix("spell-prestidigitation:trick:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "prestidigitation" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Prestidigitation right now.")
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Prestidigitation: a brief shower of sparks brushes road grime "
                "from their cloak and leaves a faint glowing mark for 1 hour."
            )
            return

        if action_id.startswith("primal-knowledge:"):
            _, op, uid = action_id.split(":", 2)
            unit = units.get(uid)
            if unit is None:
                raise ValueError("That hero is not in this party.")
            from srd.barbarian import end_rage, enter_exploration_rage, raging

            if op == "start":
                enter_exploration_rage(unit)
                # Classes → Barbarian → Level 1: Rage (p. 29): cannot maintain Concentration.
                self._w4_end_concentration(unit)
                self._note_learned(
                    f"{unit.name} enters Rage to channel Primal Knowledge (up to 10 minutes): "
                    "Acrobatics, Intimidation, Perception, Stealth, and Survival checks use Strength with Advantage."
                )
                return
            if op == "end":
                if not raging(unit):
                    raise ValueError("Rage is not active.")
                end_rage(unit)
                self._note_learned(f"{unit.name} lets Primal Knowledge Rage subside.")
                return
            raise ValueError("Invalid Primal Knowledge action.")

        if action_id.startswith("spell-goodberry:cast:"):
            from srd.wave_d2 import GOODBERRY_DURATION_ROUNDS
            uid = action_id.removeprefix("spell-goodberry:cast:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "goodberry" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Goodberry right now.")
            cost_note = self._w4_spend_slot_or_free(caster, "goodberry", 1)
            caster.feature_uses["goodberries"] = caster.feature_uses.get("goodberries", 0) + 10
            caster.timed_conditions["goodberry_stock"] = GOODBERRY_DURATION_ROUNDS
            self._elapse(1)
            total = caster.feature_uses["goodberries"]
            self._note_learned(
                f"{caster.name} casts Goodberry ({cost_note}), conjuring 10 magical berries ({total} in hand; lasts 24 hours)."
            )
            return

        if action_id.startswith("spell-eat-goodberry:"):
            uid = action_id.removeprefix("spell-eat-goodberry:")
            hero = units.get(uid)
            if hero is None or hero.hp <= 0 or hero.dead:
                raise ValueError("Only a conscious hero can eat a Goodberry.")
            if "healing_blocked" in hero.conditions:
                raise ValueError("Chill Touch prevents regaining Hit Points.")
            if hero.hp >= hero.hp_max:
                raise ValueError(f"{hero.name} is already at full Hit Points.")
            holder = next(
                (
                    units[s.id]
                    for s in self.party_slots
                    if s.id in units and units[s.id].feature_uses.get("goodberries", 0) > 0
                ),
                None,
            )
            if holder is None:
                raise ValueError("No Goodberries remain.")
            left = max(0, holder.feature_uses.get("goodberries", 0) - 1)
            if left > 0:
                holder.feature_uses["goodberries"] = left
            else:
                holder.feature_uses.pop("goodberries", None)
                holder.timed_conditions.pop("goodberry_stock", None)
            hero.hp = min(hero.hp_max, hero.hp + 1)
            self.party_hp[hero.id] = (hero.hp, hero.hp_max)
            self._elapse(1)
            self._note_learned(
                f"{hero.name} eats a Goodberry and regains 1 Hit Point ({hero.hp}/{hero.hp_max} HP; {left} left)."
            )
            return

        if action_id.startswith("spell-wild-companion:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "wild_companion" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot use Wild Companion right now.")
            if mode == "ws":
                if caster.feature_uses.get("wild_shape", 0) <= 0:
                    raise ValueError("No Wild Shape uses remaining.")
                caster.feature_uses["wild_shape"] -= 1
                cost_note = "Wild Shape"
            elif mode == "slot":
                cost_note = self._w4_spend_slot_or_free(caster, "find_familiar", 1)
            else:
                raise ValueError("Invalid Wild Companion payment mode.")
            caster.familiar_state = {
                "active": True,
                "dismissed": False,
                "form": "owl",
                "creature_type": "fey",
                "source": "wild_companion",
                "expires_on_long_rest": True,
            }
            self._elapse(1)
            self._note_learned(
                f"{caster.name} uses Wild Companion ({cost_note}), summoning a Fey Owl familiar (lasts until Long Rest)."
            )
            return

        if action_id.startswith("spell-find-familiar:"):
            from srd.wave_d2 import FIND_FAMILIAR_CAST_ROUNDS, FIND_FAMILIAR_INCENSE_GP
            _, mode, ctype, uid = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster) or slot is None:
                raise ValueError("That hero cannot cast Find Familiar right now.")
            if ctype not in {"fey", "celestial", "fiend"}:
                raise ValueError("Choose Celestial, Fey, or Fiend for your familiar.")
            if self.currency < FIND_FAMILIAR_INCENSE_GP:
                raise ValueError(f"Find Familiar requires {FIND_FAMILIAR_INCENSE_GP} gp of burning incense.")
            if mode == "ritual":
                if not can_cast_ritual(caster, "find_familiar", slot.record):
                    raise ValueError("Find Familiar cannot be cast as a Ritual by this hero.")
                cost_note = f"70-minute Ritual, {FIND_FAMILIAR_INCENSE_GP} gp incense"
                rounds = FIND_FAMILIAR_CAST_ROUNDS + RITUAL_EXTRA_ROUNDS
            elif mode == "slot":
                if "find_familiar" not in granted_ability_ids_for(caster):
                    raise ValueError("Find Familiar is not prepared.")
                slot_note = self._w4_spend_slot_or_free(caster, "find_familiar", 1)
                cost_note = f"{slot_note}, 1 hour, {FIND_FAMILIAR_INCENSE_GP} gp incense"
                rounds = FIND_FAMILIAR_CAST_ROUNDS
            else:
                raise ValueError("Invalid Find Familiar casting mode.")
            self.currency -= FIND_FAMILIAR_INCENSE_GP
            caster.familiar_state = {
                "active": True,
                "dismissed": False,
                "form": "owl",
                "creature_type": ctype,
                "source": "find_familiar",
                "expires_on_long_rest": False,
            }
            self._elapse(rounds)
            self._note_learned(
                f"{caster.name} casts Find Familiar ({cost_note}), summoning a {ctype.title()} Owl familiar."
            )
            return

        if action_id.startswith("spell-familiar-toggle:"):
            _, op, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or not (caster.familiar_state or {}).get("active"):
                raise ValueError("No active familiar to toggle.")
            if op == "dismiss":
                caster.familiar_state = {**caster.familiar_state, "dismissed": True}
                self._elapse(1)
                self._note_learned(f"{caster.name} temporarily dismisses their Owl familiar into its pocket dimension.")
                return
            if op == "reappear":
                caster.familiar_state = {**caster.familiar_state, "dismissed": False}
                self._elapse(1)
                self._note_learned(f"{caster.name}'s Owl familiar reappears beside them.")
                return
            raise ValueError("Invalid familiar toggle action.")

        if action_id.startswith("spell-unseen-servant:"):
            from srd.wave_d2 import UNSEEN_SERVANT_DURATION_ROUNDS
            parts = action_id.split(":", 3)
            op = parts[1]
            uid = parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if op == "dismiss":
                if caster is None or caster.timed_conditions.get("unseen_servant_explore", 0) <= 0:
                    raise ValueError("No active Unseen Servant to dismiss.")
                caster.timed_conditions.pop("unseen_servant_explore", None)
                self._note_learned(f"{caster.name} dismisses their Unseen Servant.")
                return
            if op == "open":
                container_id = parts[3]
                if not self._w4_caster_eligible(caster) or caster.timed_conditions.get("unseen_servant_explore", 0) <= 0:
                    raise ValueError("No active Unseen Servant is available.")
                container = self.ir.container(container_id)
                if container.location != self.location_id:
                    raise ValueError("That container is not here.")
                if container.id in self.opened:
                    raise ValueError("Already open.")
                if (container.hidden_under or container.perception_dc) and container.id not in self.revealed_containers:
                    raise ValueError("You have not found it.")
                if container.locked:
                    raise ValueError("Unseen Servant cannot unlock a locked container.")
                trapped = bool(
                    container.trap_damage
                    and container.id not in self.equipment_state["traps"]
                )
                if trapped:
                    self.equipment_state["traps"][container.id] = "triggered"
                if container.trap_spec is not None:
                    self._trigger_typed_trap(container.trap_spec, remote_safe=True)
                self.opened.add(container.id)
                self._cache_reward(container)
                for item_id in container.contents:
                    if item_id.startswith("clue."):
                        self._examine(item_id)
                    elif item_id.startswith("item."):
                        self._grant_item(item_id)
                self._elapse(1)
                if trapped:
                    self._note_learned(
                        f"{caster.name}'s Unseen Servant opens the container from up to 60 feet away; "
                        "the spring blade snaps harmlessly into empty air."
                    )
                else:
                    self._note_learned(
                        f"{caster.name}'s Unseen Servant opens the container safely from up to 60 feet away."
                    )
                return
            if not self._w4_caster_eligible(caster) or slot is None:
                raise ValueError("That hero cannot cast Unseen Servant right now.")
            if op == "ritual":
                if not can_cast_ritual(caster, "unseen_servant", slot.record):
                    raise ValueError("Unseen Servant cannot be cast as a Ritual by this hero.")
                self._elapse(RITUAL_EXTRA_ROUNDS)
                cost_note = "10-minute Ritual"
            elif op == "slot":
                if "unseen_servant" not in granted_ability_ids_for(caster):
                    raise ValueError("Unseen Servant is not prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "unseen_servant", 1)
                self._elapse(1)
            else:
                raise ValueError("Invalid Unseen Servant action.")
            caster.timed_conditions["unseen_servant_explore"] = UNSEEN_SERVANT_DURATION_ROUNDS
            self._note_learned(
                f"{caster.name} casts Unseen Servant ({cost_note}): an Invisible force attends the party for 1 hour (60 ft, 30 lb)."
            )
            return

        if action_id == "spell-feather-fall-guard:toggle":
            if "flag.feather_fall_off" in self.flags:
                self.flags.discard("flag.feather_fall_off")
                self._note_learned("Feather Fall pit-trap Reaction enabled.")
            else:
                self.flags.add("flag.feather_fall_off")
                self._note_learned("Feather Fall pit-trap Reaction disabled.")
            return

        raise ValueError(f"Unknown utility spell action: {action_id}")

    def _w4_weather_forecast(self: WorldSession) -> str:
        """Druidcraft → Weather Sensor, rules/SRD_CC_v5.2.pdf p. 126."""
        if self._is_mill():
            return (
                "a miniature slate-gray cloud drifts and beads with mist — heavy river damp "
                "and intermittent drizzle over the mill valley for the next 24 hours."
            )
        if self.ir.adventure.id == "hollowbeck":
            return (
                "a pale wisp of cold fog curls and condenses — chill overcast skies and hill "
                "mist lingering over Hollowbeck for the next 24 hours."
            )
        return (
            "a tiny golden orb gleams briefly before fading — dry, cool skies for the next 24 hours."
        )

    # ------------------------------------------------------------------
    # Location-specific authored scans
    # ------------------------------------------------------------------

    def _w4_detect_magic_scan(self: WorldSession) -> list[str]:
        """Detect Magic p. 123: visible magical items/effects within 30 ft; blocked by lead."""
        loc = self._location()
        findings: list[str] = []

        # 1) Lead-box shielding in Hollowbeck Crypt (SRD p. 123: blocked by a thin sheet of lead)
        if "container.lead_box" in loc.contains and "container.lead_box" not in self.opened:
            findings.append(
                "A thin sheet of lead encases the sealed burial box here, blocking Detect Magic from reading inside it."
            )

        # 2) Ground items at this location
        for item_id in sorted(self.ground.get(loc.id, set())):
            item = next((i for i in self.ir.items if i.id == item_id), None)
            aura = item_magic_aura(item_id, item.srd_ref if item else None)
            if aura:
                findings.append(f"On the ground: {aura[0]} ({aura[1]} aura).")

        # 3) Uncleared authored encounter magic (e.g., Hollowbeck M7 Vale / Grey Sphere, Mill Wheel Pit Kessel)
        enc = self.ir.encounter_at(loc.id)
        if enc and enc.id not in self.cleared_encounters:
            if enc.id == "encounter.vale":
                findings.append(
                    "Corrin Vale carries magical gear: Wand of Magic Missiles (Evocation aura) "
                    "and a Potion of Healing (Abjuration aura)."
                )
            elif enc.id == "encounter.kessel":
                findings.append(
                    "A cold, lingering Necromancy aura clings to the drowned figure in the wheel pit."
                )

        # 4) Hollowbeck Grey Sphere (plot item, mechanical_effect: None)
        if loc.id == "loc.m7" or self._has_item("item.sphere"):
            if loc.id == "loc.m7" or "item.sphere" in self.inventory:
                findings.append(
                    "The Grey Sphere radiates no identifiable spell school — only a faint, inert stillness."
                )

        # 5) Party carried magic items (honoring Arcanist's Magic Aura False Aura, SRD p. 111)
        party_auras: list[str] = []
        seen_fa: set[str] = set()
        for item_id, qty in sorted(self.inventory.items()):
            if qty <= 0:
                continue
            item = next((i for i in self.ir.items if i.id == item_id), None)
            fa = self._w4_false_aura_for(item_id) if hasattr(self, "_w4_false_aura_for") else None
            if fa == "nonmagical":
                seen_fa.add(item_id)
                continue
            if fa:
                seen_fa.add(item_id)
                dname = self.item_names.get(item_id, item.name if item else item_id)
                party_auras.append(f"{dname} ({fa.title()})")
                continue
            aura = item_magic_aura(item_id, item.srd_ref if item else None)
            if aura:
                party_auras.append(f"{aura[0]} ({aura[1]})")
        for slot in self.party_slots:
            if slot.record:
                for st in slot.record.stash:
                    fa = self._w4_false_aura_for(st.id) if hasattr(self, "_w4_false_aura_for") else None
                    if fa == "nonmagical":
                        continue
                    aura = item_magic_aura(st.id)
                    if fa:
                        entry = f"{st.name} ({fa.title()})"
                        if entry not in party_auras:
                            party_auras.append(entry)
                    elif aura and f"{aura[0]} ({aura[1]})" not in party_auras:
                        party_auras.append(f"{aura[0]} ({aura[1]})")
                for st in slot.record.carried:
                    if st.id in seen_fa:
                        continue
                    fa = self._w4_false_aura_for(st.id) if hasattr(self, "_w4_false_aura_for") else None
                    if fa and fa != "nonmagical":
                        seen_fa.add(st.id)
                        party_auras.append(f"{st.name} ({fa.title()})")
        if party_auras:
            findings.append("Carried by the party: " + ", ".join(party_auras) + ".")

        # 5b) Active room wards & social spells (Alarm, Arcane Lock, Magic Mouth, Illusory Script, Zone of Truth)
        if hasattr(self, "_w4_ward_magic_auras_here"):
            findings.extend(self._w4_ward_magic_auras_here())
        if hasattr(self, "_w4_social_magic_auras_here"):
            findings.extend(self._w4_social_magic_auras_here())
        if hasattr(self, "_w4_illusion_magic_auras_here"):
            findings.extend(self._w4_illusion_magic_auras_here())
        if hasattr(self, "_w5_l3_magic_auras_here"):
            findings.extend(self._w5_l3_magic_auras_here())

        # 6) Active spell effects on party members
        active_spells: list[str] = []
        for unit in self._resource_units().values():
            for src in unit.status_sources:
                sp = src.get("spell")
                if not sp or sp == "detect_magic":
                    continue
                school = spell_school(sp)
                if school:
                    entry = f"{sp.replace('_', ' ').title()} ({school}) on {unit.name}"
                    if entry not in active_spells:
                        active_spells.append(entry)
        if active_spells:
            findings.append("Active party spells: " + "; ".join(active_spells) + ".")

        # 7) Armed magical traps at this location (e.g., Fire-Casting Statue → Evocation)
        from srd.traps import SRD_TRAPS
        for trap in self._typed_traps_at():
            st = self._typed_trap_state(trap.id)
            if st["status"] != "armed":
                continue
            school = SRD_TRAPS[trap.kind].magic_school
            if school:
                title = trap.label or SRD_TRAPS[trap.kind].name
                findings.append(f"Magical mechanism: {title} radiates an {school} aura.")
        return findings

    def _w4_nearby_beast_hint(self: WorldSession) -> str:
        loc = self._location()
        adjacent_ids = {ex.to for ex in loc.exits} | {loc.id}
        for enc in self.ir.encounters:
            if enc.id in self.cleared_encounters or enc.location not in adjacent_ids:
                continue
            if enc.id == "encounter.dogs":
                return (
                    "Below in the Grain Store you catch the low snarls and hungry whines "
                    "of scavenger dogs — you can parley with them when you meet."
                )
            if enc.id == "encounter.rats":
                return (
                    "Sharp chittering echoes from the Flooded Drift — swarms of rats "
                    "wait in the dark, and you can parley with them when you meet."
                )
        return "You can comprehend and parley with any undamaged wild Beasts you encounter."

    def _w4_find_traps_scan(self: WorldSession) -> str:
        """Find Traps p. 131: reveals presence & general nature, not exact location; ignores natural hazards."""
        from srd.traps import SRD_TRAPS
        loc = self._location()
        natures: list[str] = []
        for ref in loc.contains:
            if ref.startswith("container."):
                c = self.ir.container(ref)
                if c.trap_damage and c.id not in self.opened and c.id not in self.equipment_state["traps"]:
                    natures.append("a spring-loaded cutting mechanism")
        for trap in self._typed_traps_at():
            if self._typed_trap_state(trap.id)["status"] == "armed":
                nature = SRD_TRAPS[trap.kind].nature
                if nature not in natures:
                    natures.append(nature)
        if natures:
            joined = "; ".join(natures)
            return (
                f"You sense a constructed mechanical trap within line of sight — {joined} — "
                "though the spell does not pinpoint its exact location."
            )
        if "obstacle.roof_gap" in loc.contains and "obstacle.roof_gap" not in self.open_obstacles:
            return (
                "No constructed traps are sensed within line of sight "
                "(Find Traps does not reveal natural hazards such as the unstable mine roof)."
            )
        return "You sense no constructed traps within line of sight."
