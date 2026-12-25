"""Exploration consumers & two-step prompts for W4 Batch C (4 ward/lock/aura spells).

Canonical rules: Spell Descriptions (Alarm p. 107, Arcane Lock p. 110,
Arcanist's Magic Aura pp. 110–111, Magic Mouth p. 146), Knock (p. 143),
Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept (p. 78),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.status import remove_status, sync_status
from srd.w4_divination import ONE_MINUTE_ROUNDS
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    unit_ability_ids_readonly as granted_ability_ids_for,
)
from srd.w4_wards import (
    ARCANE_LOCK_COST_GP,
    EIGHT_HOURS_ROUNDS,
    FALSE_AURA_CHOICES,
    KNOCK_SUPPRESS_ROUNDS,
    MAGIC_MOUTH_COST_GP,
    MAGIC_MOUTH_TEMPLATES,
    TWENTY_FOUR_HOURS_ROUNDS,
    mask_choices_for,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_ward_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    slot: int = 2,
    **extra,
) -> None:
    remove_status(target, spell=spell, source=caster.id)
    entry: dict = {
        "spell": spell,
        "source": caster.id,
        "side": caster.controller,
        "conditions": list(conditions),
        "rounds": rounds,
        "concentration": False,
        "slot": slot,
        **extra,
    }
    target.status_sources.append(entry)
    sync_status(target)


class W4WardsWorld:
    # ------------------------------------------------------------------
    # Consumed currency helpers (accepted C1 contract)
    # ------------------------------------------------------------------

    def _w4_gp_cost_info(self: WorldSession, gp: int) -> tuple[int, str]:
        if self._is_mill():
            return gp * 10, f"{gp * 10} sp ({gp} gp)"
        return gp, f"{gp} gp"

    def _w4_gp_afford(self: WorldSession, gp: int, dust_name: str) -> tuple[bool, str | None, str]:
        cost, label = self._w4_gp_cost_info(gp)
        if self.currency >= cost:
            return True, None, label
        return False, f"Requires {dust_name} worth {label} (consumed by the spell).", label

    def _w4_gp_spend(self: WorldSession, gp: int, dust_name: str) -> str:
        ok, reason, label = self._w4_gp_afford(gp, dust_name)
        if not ok:
            raise ValueError(reason or f"Not enough funds for {dust_name}.")
        cost, _ = self._w4_gp_cost_info(gp)
        self.currency -= cost
        return label

    # ------------------------------------------------------------------
    # Ward state queries, O(1) ticking, Detect Magic & Magic Mouth triggers
    # ------------------------------------------------------------------

    def _w4_alarm_active_here(self: WorldSession) -> dict | None:
        alarms = self.equipment_state.get("alarms")
        if not isinstance(alarms, dict):
            return None
        row = alarms.get(self.location_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            alarms.pop(self.location_id, None)
            return None
        return row

    def _w4_arcane_locks_here(self: WorldSession) -> list[tuple[str, dict]]:
        locks = self.equipment_state.get("arcane_locks")
        if not isinstance(locks, dict):
            return []
        return [
            (key, row)
            for key, row in sorted(locks.items())
            if isinstance(row, dict) and row.get("location") == self.location_id
        ]

    def _w4_false_aura_for(self: WorldSession, item_id: str) -> str | None:
        """Return active False Aura ('nonmagical' or school name) for item_id, else None."""
        auras = self.equipment_state.get("false_auras")
        if not isinstance(auras, dict):
            return None
        row = auras.get(item_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            auras.pop(item_id, None)
            return None
        return str(row.get("aura") or "").strip().lower() or None

    def _w4_ward_magic_auras_here(self: WorldSession) -> list[str]:
        """Detect Magic findings for active Batch C wards in the current location."""
        findings: list[str] = []
        alarm = self._w4_alarm_active_here()
        if alarm is not None:
            mode_label = "Mental" if alarm.get("mode") == "mental" else "Audible"
            findings.append(f"Ward: {mode_label} Alarm (Abjuration) guards this perimeter.")
        for _, row in self._w4_arcane_locks_here():
            suppressed = int(row.get("suppressed_until", 0)) > self.elapsed_rounds
            suffix = " (suppressed by Knock)" if suppressed else ""
            findings.append(f"Ward: Arcane Lock (Abjuration) seals {row.get('label', 'threshold')}{suffix}.")
        mouths = self.equipment_state.get("magic_mouths")
        if isinstance(mouths, dict):
            for row in mouths.get(self.location_id, []) or []:
                if isinstance(row, dict):
                    findings.append(
                        f"Ward: Magic Mouth (Illusion) awaits on {row.get('object_label', 'an object')} "
                        f"({row.get('template_title', 'message')})."
                    )
        return findings

    def _w4_tick_ward_effects(self: WorldSession, rounds: int) -> None:
        """O(1) decrement for 24-hr Arcanist's Magic Aura and expiry for 8-hr Alarm & False Auras."""
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        # 1) O(1) decrement of Arcanist's Magic Aura on party units
        for unit in self._resource_units().values():
            changed = False
            kept = []
            for eff in unit.status_sources:
                if eff.get("spell") == "arcanists_magic_aura":
                    eff["rounds"] = max(0, int(eff.get("rounds", 0)) - rounds)
                    if eff["rounds"] > 0:
                        kept.append(eff)
                    else:
                        changed = True
                else:
                    kept.append(eff)
            if changed:
                unit.status_sources = kept
                sync_status(unit)
                self._note_learned(f"Arcanist’s Magic Aura fades from {unit.name}.")
        # 2) Expire Alarms
        alarms = self.equipment_state.get("alarms")
        if isinstance(alarms, dict):
            for loc_id in [k for k, v in alarms.items() if isinstance(v, dict) and int(v.get("expires_round", 0)) <= new_round]:
                alarms.pop(loc_id, None)
        # 3) Expire False Auras
        auras = self.equipment_state.get("false_auras")
        if isinstance(auras, dict):
            for iid in [k for k, v in auras.items() if isinstance(v, dict) and int(v.get("expires_round", 0)) <= new_round]:
                auras.pop(iid, None)

    def _w4_trigger_magic_mouths_on_entry(self: WorldSession, loc_id: str) -> None:
        """Fire any armed Magic Mouth wards planted in loc_id when entering the room."""
        mouths = self.equipment_state.get("magic_mouths")
        if not isinstance(mouths, dict):
            return
        entries = mouths.get(loc_id)
        if not isinstance(entries, list) or not entries:
            return
        remaining = []
        for row in entries:
            if not isinstance(row, dict):
                continue
            caster_name = row.get("caster_name", "A voice")
            msg = row.get("message", "")
            repeating = bool(row.get("repeating", False))
            repeat_note = " (Repeating ward stays armed.)" if repeating else " (One-time ward ends.)"
            self._note_learned(
                f"Magic Mouth triggers in {caster_name}'s voice: \"{msg}\"{repeat_note}"
            )
            if repeating:
                remaining.append(row)
        if remaining:
            mouths[loc_id] = remaining
        else:
            mouths.pop(loc_id, None)

    # ------------------------------------------------------------------
    # Target builders for Arcane Lock & Arcanist's Magic Aura
    # ------------------------------------------------------------------

    def _w4_arcane_lock_targets_here(self: WorldSession) -> list[tuple[str, str]]:
        """Return lockable exits and containers in the current room: [(key, label)]."""
        loc = self._location()
        existing = self.equipment_state.get("arcane_locks", {})
        targets: list[tuple[str, str]] = []
        for ex in loc.exits:
            key = f"exit:{loc.id}:{ex.to}"
            if key in existing:
                continue
            dest_label = self._w4_location_label(ex.to)
            targets.append((key, f"Passage toward {dest_label}"))
        for ref in loc.contains:
            if not ref.startswith("container."):
                continue
            container = self.ir.container(ref)
            if (container.hidden_under or container.perception_dc) and ref not in self.revealed_containers:
                continue
            key = f"container:{container.id}"
            if key in existing:
                continue
            cname = container.id.replace("container.", "").replace("_", " ").title()
            targets.append((key, f"Container: {cname}"))
        return targets

    def _w4_false_aura_items(self: WorldSession) -> list[tuple[str, str]]:
        """Items eligible for False Aura (carried adventure items, stashed magic items, ground items)."""
        seen: set[str] = set()
        items: list[tuple[str, str]] = []
        loc = self._location()
        for item_id, qty in sorted(self.inventory.items()):
            if qty <= 0 or item_id in seen:
                continue
            seen.add(item_id)
            name = self.item_names.get(item_id, item_id.replace("item.", "").replace("_", " ").title())
            items.append((item_id, f"{name} (carried)"))
        for item_id in sorted(self.ground.get(loc.id, set())):
            if item_id in seen:
                continue
            seen.add(item_id)
            name = self.item_names.get(item_id, item_id.replace("item.", "").replace("_", " ").title())
            items.append((item_id, f"{name} (ground)"))
        for slot in self.party_slots:
            if slot.record:
                for st in slot.record.carried[:4]:
                    if st.id in seen:
                        continue
                    seen.add(st.id)
                    items.append((st.id, f"{st.name} ({slot.name})"))
                    if len(items) >= 8:
                        break
        return items

    # ------------------------------------------------------------------
    # Drawer action builder
    # ------------------------------------------------------------------

    def _w4_batch_c_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        """Batch C wards/locks/auras in the 'Utility spells' exploration drawer."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

        alarm_here = self._w4_alarm_active_here()
        locks_here = self._w4_arcane_locks_here()
        lock_targets = self._w4_arcane_lock_targets_here()

        # If an Arcane Lock is active here and any hero can cast Knock, offer Knock suppression (SRD p. 143)
        active_unsuppressed_locks = [
            (key, row) for key, row in locks_here
            if int(row.get("suppressed_until", 0)) <= self.elapsed_rounds
        ]
        if active_unsuppressed_locks:
            for slot in self.party_slots:
                caster = units.get(slot.id)
                if caster is None or not self._w4_caster_eligible(caster):
                    continue
                if "knock" not in granted_ability_ids_for(caster):
                    continue
                ok, reason, cost_label = self._w4_slot_status(caster, "knock", 2)
                for lkey, lrow in active_unsuppressed_locks:
                    rows.append(
                        WorldActionView(
                            id=f"spell-knock-arcane-lock:{caster.id}:{lkey}",
                            label=(
                                f"Suppress Arcane Lock on {lrow.get('label', 'threshold')} with Knock "
                                f"({caster.name}, {cost_label}, 10 min — loud 300-ft knock)"
                            ),
                            verb="utility_spell",
                            enabled=ok,
                            reason=reason,
                        )
                    )

        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            granted = granted_ability_ids_for(caster)
            eligible = self._w4_caster_eligible(caster)
            elig_reason = (
                None
                if eligible
                else (
                    UNTRAINED_ARMOR_CAST_REASON
                    if unit_untrained_armor(caster)
                    else "This hero cannot cast spells now."
                )
            )

            # 1. Alarm (Ranger/Wizard L1, 1 min or 11-min Ritual / Ritual Adept, 8 hr)
            if alarm_here is not None and alarm_here.get("caster_id") == caster.id:
                rem_min = max(1, (int(alarm_here["expires_round"]) - self.elapsed_rounds + 9) // 10)
                mode_label = "Mental" if alarm_here.get("mode") == "mental" else "Audible"
                rows.append(
                    WorldActionView(
                        id=f"spell-alarm:dismiss:{caster.id}",
                        label=f"Dismiss {mode_label} Alarm ({caster.name}, {rem_min} min left — Surprise ward)",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            else:
                if "alarm" in granted:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "alarm", 1)
                    rows.append(
                        WorldActionView(
                            id=f"spell-alarm:prompt:slot:{caster.id}",
                            label=f"Cast Alarm… ({caster.name}, {cost_label}, 1 min, 8 hr)",
                            verb="utility_spell",
                            enabled=eligible and ok,
                            reason=elig_reason or slot_reason,
                        )
                    )
                if can_cast_ritual(caster, "alarm", slot.record):
                    prefix = "Ritual" if "alarm" in granted else "Ritual Adept"
                    rows.append(
                        WorldActionView(
                            id=f"spell-alarm:prompt:ritual:{caster.id}",
                            label=f"{prefix}: Alarm… ({caster.name}, 11 min, 8 hr, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )

            # 2. Arcane Lock (Wizard L2, Action, 25 gp gold dust consumed, Until dispelled)
            if "arcane_lock" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "arcane_lock", 2)
                gold_ok, gold_reason, gold_label = self._w4_gp_afford(ARCANE_LOCK_COST_GP, "gold dust")
                no_target = None if lock_targets else "All passages and containers here are already Arcane Locked."
                rows.append(
                    WorldActionView(
                        id=f"spell-arcane-lock:prompt:{caster.id}",
                        label=f"Arcane Lock… ({caster.name}, {cost_label}, {gold_label})",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and gold_ok and bool(lock_targets),
                        reason=elig_reason or no_target or gold_reason or slot_reason,
                    )
                )

            # 3. Arcanist's Magic Aura (Wizard L2, Action, 24 hr — Mask creature or False Aura object)
            if "arcanists_magic_aura" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "arcanists_magic_aura", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-magic-aura:prompt:{caster.id}",
                        label=f"Arcanist’s Magic Aura… ({caster.name}, {cost_label}, 24 hr)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot,
                        reason=elig_reason or slot_reason,
                    )
                )

            # 4. Magic Mouth (Bard/Wizard L2, 1 min or 11-min Ritual / Ritual Adept, 10 gp jade dust)
            gold_ok_mm, gold_reason_mm, gold_label_mm = self._w4_gp_afford(MAGIC_MOUTH_COST_GP, "jade dust")
            if "magic_mouth" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "magic_mouth", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-magic-mouth:prompt:slot:{caster.id}",
                        label=f"Magic Mouth… ({caster.name}, {cost_label}, 1 min, {gold_label_mm})",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and gold_ok_mm,
                        reason=elig_reason or gold_reason_mm or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "magic_mouth", slot.record):
                prefix = "Ritual" if "magic_mouth" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-magic-mouth:prompt:ritual:{caster.id}",
                        label=f"{prefix}: Magic Mouth… ({caster.name}, 11 min, {gold_label_mm}, no slot)",
                        verb="utility_spell",
                        enabled=eligible and gold_ok_mm,
                        reason=elig_reason or gold_reason_mm,
                    )
                )

        return rows

    # ------------------------------------------------------------------
    # Sticky two-step prompt view (reuses WorldPromptView)
    # ------------------------------------------------------------------

    def _w4_batch_c_prompt_view(self: WorldSession) -> WorldPromptView | None:
        if self.mode != "explore" or self.dialogue_node:
            return None
        prompt = getattr(self, "_utility_prompt", None)
        if not prompt:
            return None
        kind = prompt.get("kind")
        uid = prompt.get("caster_id", "")
        mode = prompt.get("mode", "slot")
        caster = self._resource_units().get(uid)
        if caster is None or not self._w4_caster_eligible(caster):
            self._utility_prompt = None
            return None

        if kind == "alarm":
            cost_desc = "11-min Ritual, no slot" if mode == "ritual" else "L1 slot, 1 min"
            return WorldPromptView(
                id=f"alarm:{mode}:{uid}",
                title=f"Alarm — {caster.name}",
                description=(
                    f"Ward {self._location().name} for 8 hours ({cost_desc}); alerts the party and "
                    "prevents Surprise here. Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-alarm-pick:{mode}:{uid}:mental",
                        label="Mental Alarm — silent mental ping within 1 mile (awakens if asleep)",
                        verb="utility_prompt",
                        enabled=True,
                    ),
                    WorldActionView(
                        id=f"spell-alarm-pick:{mode}:{uid}:audible",
                        label="Audible Alarm — handbell rings for 10 seconds within 60 ft",
                        verb="utility_prompt",
                        enabled=True,
                    ),
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "arcane_lock":
            _, gold_label = self._w4_gp_cost_info(ARCANE_LOCK_COST_GP)
            targets = self._w4_arcane_lock_targets_here()
            if not targets:
                self._utility_prompt = None
                return None
            return WorldPromptView(
                id=f"arcane_lock:slot:{uid}",
                title=f"Arcane Lock — {caster.name}",
                description=(
                    f"Choose a passage or container to seal Until dispelled (L2 slot, consumes {gold_label} gold dust; "
                    "party passes freely). Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-arcane-lock-pick:{uid}:{tkey}",
                        label=f"Seal {tlabel}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for tkey, tlabel in targets
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "magic_aura_root":
            options: list[WorldActionView] = []
            units = self._resource_units()
            for slot in self.party_slots:
                hero = units.get(slot.id)
                if hero is None or hero.dead or hero.hp <= 0:
                    continue
                options.append(
                    WorldActionView(
                        id=f"spell-magic-aura-stage:{uid}:mask:{hero.id}",
                        label=f"Mask (Creature): {hero.name} — disguise creature type (24 hr)",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            for item_id, item_label in self._w4_false_aura_items():
                options.append(
                    WorldActionView(
                        id=f"spell-magic-aura-stage:{uid}:false_aura:{item_id}",
                        label=f"False Aura (Object): {item_label} (24 hr)",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            return WorldPromptView(
                id=f"magic_aura_root:slot:{uid}",
                title=f"Arcanist’s Magic Aura — {caster.name}",
                description=(
                    "Choose a willing creature to Mask or an object to give a False Aura (L2 slot, 24 hr). "
                    "Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "magic_aura_mask":
            target_id = prompt.get("target_id", "")
            target = self._resource_units().get(target_id)
            if target is None or target.dead:
                self._utility_prompt = None
                return None
            return WorldPromptView(
                id=f"magic_aura_mask:slot:{uid}:{target_id}",
                title=f"Arcanist’s Magic Aura (Mask) — {target.name}",
                description=(
                    f"Choose a creature type for {target.name} (24 hr; spells & magical effects treat them "
                    "as this type). Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-magic-aura-apply:{uid}:mask:{target_id}:{ctype}",
                        label=clabel,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for ctype, clabel in mask_choices_for(target)
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "magic_aura_false_aura":
            item_id = prompt.get("target_id", "")
            item_label = prompt.get("target_label", item_id)
            return WorldPromptView(
                id=f"magic_aura_false_aura:slot:{uid}:{item_id}",
                title=f"Arcanist’s Magic Aura (False Aura) — {item_label}",
                description=(
                    "Choose how this object appears to Detect Magic and aura-sensing spells for 24 hr. "
                    "Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-magic-aura-apply:{uid}:false_aura:{item_id}:{aura_key}",
                        label=aura_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for aura_key, aura_label in FALSE_AURA_CHOICES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "magic_mouth":
            _, gold_label = self._w4_gp_cost_info(MAGIC_MOUTH_COST_GP)
            cost_desc = f"11-min Ritual, {gold_label} jade dust, no slot" if mode == "ritual" else f"L2 slot, 1 min, {gold_label} jade dust"
            options: list[WorldActionView] = []
            for tid, title, trig, _msg in MAGIC_MOUTH_TEMPLATES:
                options.append(
                    WorldActionView(
                        id=f"spell-magic-mouth-pick:{mode}:{uid}:{tid}:once",
                        label=f"{title} (One-time) — {trig}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
                options.append(
                    WorldActionView(
                        id=f"spell-magic-mouth-pick:{mode}:{uid}:{tid}:repeat",
                        label=f"{title} (Repeating) — {trig}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            return WorldPromptView(
                id=f"magic_mouth:{mode}:{uid}",
                title=f"Magic Mouth — {caster.name}",
                description=(
                    f"Implant a spoken message (≤25 words) into an object in {self._location().name} "
                    f"({cost_desc}, Until dispelled). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        return None

    # ------------------------------------------------------------------
    # Action dispatcher for Batch C
    # ------------------------------------------------------------------

    def _w4_batch_c_action(self: WorldSession, action_id: str) -> bool:
        """Handle Batch C exploration actions. Returns True if handled."""
        units = self._resource_units()

        # 1. Alarm
        if action_id.startswith("spell-alarm:dismiss:"):
            uid = action_id.removeprefix("spell-alarm:dismiss:")
            alarms = self.equipment_state.get("alarms", {})
            if isinstance(alarms, dict) and self.location_id in alarms:
                alarms.pop(self.location_id, None)
                caster = units.get(uid)
                cname = caster.name if caster else "The caster"
                self._note_learned(f"{cname} dismisses the Alarm ward in {self._location().name}.")
                return True
            raise ValueError("No active Alarm to dismiss here.")

        if action_id.startswith("spell-alarm:prompt:"):
            _, _, mode, uid = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Alarm right now.")
            if mode == "slot":
                if "alarm" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Alarm prepared.")
                ok, reason, _ = self._w4_slot_status(caster, "alarm", 1)
                if not ok:
                    raise ValueError(reason or "No spell slot remaining.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "alarm", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Alarm as a Ritual.")
            else:
                raise ValueError("Invalid Alarm mode.")
            self._utility_prompt = {"kind": "alarm", "caster_id": uid, "mode": mode}
            return True

        if action_id.startswith("spell-alarm-pick:"):
            _, mode, uid, alarm_kind = action_id.split(":", 3)
            if alarm_kind not in {"mental", "audible"}:
                raise ValueError("Choose Mental or Audible Alarm.")
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Alarm right now.")
            self._utility_prompt = None
            if mode == "slot":
                if "alarm" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Alarm prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "alarm", 1)
                elapsed = ONE_MINUTE_ROUNDS
            elif mode == "ritual":
                if not can_cast_ritual(caster, "alarm", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Alarm as a Ritual.")
                cost_note = "11-minute Ritual, no slot"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Alarm mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Alarm completes.")
                return True
            alarms = self.equipment_state.setdefault("alarms", {})
            alarms[self.location_id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "mode": alarm_kind,
                "expires_round": self.elapsed_rounds + EIGHT_HOURS_ROUNDS,
            }
            desc = (
                "a silent mental ping within 1 mile (awakens if asleep)"
                if alarm_kind == "mental"
                else "an audible handbell ringing for 10 seconds within 60 ft"
            )
            self._note_learned(
                f"{caster.name} sets a {alarm_kind.title()} Alarm ({cost_note}) across {self._location().name} "
                f"for 8 hours: {desc}. Party members are designated safe and protected against Surprise here."
            )
            return True

        # 2. Arcane Lock + Knock suppression (SRD 5.2 p. 110, p. 143)
        if action_id.startswith("spell-arcane-lock:prompt:"):
            uid = action_id.removeprefix("spell-arcane-lock:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "arcane_lock" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Arcane Lock right now.")
            ok_slot, slot_reason, _ = self._w4_slot_status(caster, "arcane_lock", 2)
            if not ok_slot:
                raise ValueError(slot_reason or "No level 2+ spell slot remaining.")
            ok_gold, gold_reason, _ = self._w4_gp_afford(ARCANE_LOCK_COST_GP, "gold dust")
            if not ok_gold:
                raise ValueError(gold_reason or "Not enough funds for Arcane Lock's gold dust.")
            if not self._w4_arcane_lock_targets_here():
                raise ValueError("No unlocked passage or container to Arcane Lock here.")
            self._utility_prompt = {"kind": "arcane_lock", "caster_id": uid, "mode": "slot"}
            return True

        if action_id.startswith("spell-arcane-lock-pick:"):
            _, uid, tkey = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "arcane_lock" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Arcane Lock right now.")
            targets = dict(self._w4_arcane_lock_targets_here())
            if tkey not in targets:
                raise ValueError("That threshold or container is not available to Arcane Lock.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "arcane_lock", 2)
            gold_note = self._w4_gp_spend(ARCANE_LOCK_COST_GP, "gold dust")
            self._elapse(1)
            locks = self.equipment_state.setdefault("arcane_locks", {})
            locks[tkey] = {
                "location": self.location_id,
                "label": targets[tkey],
                "caster_id": caster.id,
                "caster_name": caster.name,
                "suppressed_until": 0,
            }
            self._note_learned(
                f"{caster.name} casts Arcane Lock ({cost_note}, {gold_note} gold dust consumed) on "
                f"{targets[tkey]}: sealed Until dispelled against nonmagical unlocking (party passes freely)."
            )
            return True

        if action_id.startswith("spell-knock-arcane-lock:"):
            _, uid, lkey = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "knock" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Knock right now.")
            locks = self.equipment_state.get("arcane_locks", {})
            if not isinstance(locks, dict) or lkey not in locks:
                raise ValueError("That Arcane Lock is no longer present.")
            cost_note = self._w4_spend_slot_or_free(caster, "knock", 2)
            self._elapse(1)
            locks[lkey]["suppressed_until"] = self.elapsed_rounds + KNOCK_SUPPRESS_ROUNDS
            self._note_learned(
                f"{caster.name} casts Knock ({cost_note}) — a loud knock audible 300 ft away rings out, "
                f"suppressing the Arcane Lock on {locks[lkey].get('label', 'the threshold')} for 10 minutes!"
            )
            return True

        # 3. Arcanist's Magic Aura (Mask creature / False Aura object)
        if action_id.startswith("spell-magic-aura:prompt:"):
            uid = action_id.removeprefix("spell-magic-aura:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "arcanists_magic_aura" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Arcanist’s Magic Aura right now.")
            ok_slot, slot_reason, _ = self._w4_slot_status(caster, "arcanists_magic_aura", 2)
            if not ok_slot:
                raise ValueError(slot_reason or "No level 2+ spell slot remaining.")
            self._utility_prompt = {"kind": "magic_aura_root", "caster_id": uid, "mode": "slot"}
            return True

        if action_id.startswith("spell-magic-aura-stage:"):
            _, uid, submode, target_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "arcanists_magic_aura" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Arcanist’s Magic Aura right now.")
            if submode == "mask":
                self._utility_prompt = {"kind": "magic_aura_mask", "caster_id": uid, "mode": "slot", "target_id": target_id}
                return True
            if submode == "false_aura":
                items = dict(self._w4_false_aura_items())
                label = items.get(target_id, target_id)
                self._utility_prompt = {
                    "kind": "magic_aura_false_aura",
                    "caster_id": uid,
                    "mode": "slot",
                    "target_id": target_id,
                    "target_label": label,
                }
                return True
            raise ValueError("Invalid Arcanist's Magic Aura mode.")

        if action_id.startswith("spell-magic-aura-apply:"):
            _, uid, submode, target_id, value = action_id.split(":", 4)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "arcanists_magic_aura" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Arcanist’s Magic Aura right now.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "arcanists_magic_aura", 2)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 2
            self._elapse(1)
            if submode == "mask":
                target = units.get(target_id)
                if target is None or target.dead:
                    raise ValueError("Choose a willing living creature.")
                valid = {k for k, _ in mask_choices_for(target)}
                if value not in valid:
                    raise ValueError("Choose a creature type other than the target's actual type.")
                _apply_ward_status(
                    caster,
                    target,
                    "arcanists_magic_aura",
                    ["arcanists_magic_aura"],
                    rounds=TWENTY_FOUR_HOURS_ROUNDS,
                    slot=slot_rank,
                    mode="mask",
                    masked_type=value,
                )
                self._note_learned(
                    f"{caster.name} casts Arcanist’s Magic Aura (Mask, {cost_note}) on {target.name}: "
                    f"for 24 hours, spells and magical effects treat {target.name} as a {value.title()}."
                )
                return True
            if submode == "false_aura":
                valid_auras = {k for k, _ in FALSE_AURA_CHOICES}
                if value not in valid_auras:
                    raise ValueError("Choose a valid False Aura option.")
                auras = self.equipment_state.setdefault("false_auras", {})
                auras[target_id] = {
                    "aura": value,
                    "caster_id": caster.id,
                    "expires_round": self.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS,
                }
                items = dict(self._w4_false_aura_items())
                label = items.get(target_id, target_id)
                desc = "nonmagical (aura concealed)" if value == "nonmagical" else f"{value.title()} aura"
                self._note_learned(
                    f"{caster.name} casts Arcanist’s Magic Aura (False Aura, {cost_note}) on {label}: "
                    f"for 24 hours it registers as {desc} to Detect Magic and similar divinations."
                )
                return True
            raise ValueError("Invalid Arcanist's Magic Aura application.")

        # 4. Magic Mouth (Bard/Wizard L2, 1 min or 11-min Ritual / Ritual Adept, 10 gp jade dust)
        if action_id.startswith("spell-magic-mouth:prompt:"):
            _, _, mode, uid = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Magic Mouth right now.")
            ok_gold, gold_reason, _ = self._w4_gp_afford(MAGIC_MOUTH_COST_GP, "jade dust")
            if not ok_gold:
                raise ValueError(gold_reason or "Not enough funds for Magic Mouth's jade dust.")
            if mode == "slot":
                if "magic_mouth" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Magic Mouth prepared.")
                ok, reason, _ = self._w4_slot_status(caster, "magic_mouth", 2)
                if not ok:
                    raise ValueError(reason or "No level 2+ spell slot remaining.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "magic_mouth", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Magic Mouth as a Ritual.")
            else:
                raise ValueError("Invalid Magic Mouth mode.")
            self._utility_prompt = {"kind": "magic_mouth", "caster_id": uid, "mode": mode}
            return True

        if action_id.startswith("spell-magic-mouth-pick:"):
            _, mode, uid, tid, repeat_flag = action_id.split(":", 4)
            tmpl = next((t for t in MAGIC_MOUTH_TEMPLATES if t[0] == tid), None)
            if tmpl is None or repeat_flag not in {"once", "repeat"}:
                raise ValueError("Choose a valid Magic Mouth message and repeat mode.")
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Magic Mouth right now.")
            self._utility_prompt = None
            if mode == "slot":
                if "magic_mouth" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Magic Mouth prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "magic_mouth", 2)
                elapsed = ONE_MINUTE_ROUNDS
            elif mode == "ritual":
                if not can_cast_ritual(caster, "magic_mouth", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Magic Mouth as a Ritual.")
                cost_note = "11-minute Ritual, no slot"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Magic Mouth mode.")
            gold_note = self._w4_gp_spend(MAGIC_MOUTH_COST_GP, "jade dust")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Magic Mouth completes.")
                return True
            _, title, trigger_desc, message = tmpl
            repeating = repeat_flag == "repeat"
            mouths = self.equipment_state.setdefault("magic_mouths", {})
            loc_list = mouths.setdefault(self.location_id, [])
            loc_list.append({
                "caster_id": caster.id,
                "caster_name": caster.name,
                "object_label": f"a stone lintel in {self._location().name}",
                "template_id": tid,
                "template_title": title,
                "trigger": trigger_desc,
                "message": message,
                "repeating": repeating,
            })
            mode_txt = "Repeating" if repeating else "One-time"
            self._note_learned(
                f"{caster.name} implants a {mode_txt} Magic Mouth ({cost_note}, {gold_note} jade dust consumed) "
                f"in {self._location().name} ({trigger_desc}): \"{message}\""
            )
            return True

        return False
