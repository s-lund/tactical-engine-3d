"""Exploration consumers & two-step prompts for W4 Batch D (6 social/mind/messaging spells).

Canonical rules: Spell Descriptions (Animal Messenger p. 108, Detect Thoughts
p. 123, Enthrall p. 128, Illusory Script p. 142, Message pp. 148–149, Zone of
Truth p. 175), Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept
(p. 78), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.abilities import unit_spell_save_dc
from srd.saves import resolve_save
from srd.status import remove_status, sync_status
from srd.w4_divination import ONE_MINUTE_ROUNDS
from srd.w4_social import (
    ANIMAL_MESSENGER_DISPATCHES,
    FORTY_EIGHT_HOURS_ROUNDS,
    ILLUSORY_SCRIPT_COST_GP,
    ILLUSORY_SCRIPT_STYLES,
    MESSAGE_TEMPLATES,
    NPC_THOUGHT_PROFILES,
    TEN_DAYS_ROUNDS,
    TEN_MINUTES_ROUNDS,
    TWENTY_FOUR_HOURS_ROUNDS,
    is_detect_thoughts_active,
    is_enthrall_active,
)
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    unit_ability_ids_readonly as granted_ability_ids_for,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

# Authored encounter IDs whose foes know languages (Detect Thoughts p. 123).
_THINKING_ENCOUNTER_NOTES: dict[str, str] = {
    "encounter.bandits": "two wary Humanoid minds watching from stone ledges",
    "encounter.kessel": "one cold, brooding mind lingering in the water",
    "encounter.pen_guard": "a restless Humanoid guard mind keeping watch over the pen",
    "encounter.dig_floor": "several strained minds laboring across the dig floor",
    "encounter.vale": "a sharp, calculating mind presiding over the inner chamber",
    "encounter.adit": "alert sentry minds guarding the mine entrance",
    "encounter.ghoul": "a ravenous, cunning mind stalking the burial vault",
    "encounter.specter": "a bitter, chill mind hovering near the shaft",
    "encounter.row_skeletons": "faint, obedient sparks of thought moving among the graves",
}


def _apply_social_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 2,
    **extra,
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
        **extra,
    })
    sync_status(target)


class W4SocialWorld:
    # ------------------------------------------------------------------
    # Living NPC & encounter discovery helpers
    # ------------------------------------------------------------------

    def _w4_living_npcs_here(self: WorldSession) -> list[tuple[str, str]]:
        """Return [(actor_id, display_name)] for living thinking NPCs at current location."""
        loc = self._location()
        npcs: list[tuple[str, str]] = []
        seen: set[str] = set()
        for ref in loc.contains:
            if ref.startswith("actor."):
                actor = self.ir.actor(ref)
                # Exclude searchable corpses (e.g., actor.dead_miller).
                if actor.searchable and actor.dialogue is None:
                    continue
                if actor.id not in seen:
                    seen.add(actor.id)
                    npcs.append((actor.id, actor.name))
            elif ref == "encounter.pen_guard" and ref not in self.cleared_encounters:
                if "actor.pen_guard" not in seen:
                    seen.add("actor.pen_guard")
                    npcs.append(("actor.pen_guard", "Pen Guard"))
            elif ref == "encounter.vale" and ref not in self.cleared_encounters:
                if "actor.vale" not in seen:
                    seen.add("actor.vale")
                    npcs.append(("actor.vale", "Corrin Vale"))
        return npcs

    def _w4_npc_score(self: WorldSession, actor_id: str, ability: str) -> int:
        profile = NPC_THOUGHT_PROFILES.get(actor_id, {})
        return int(profile.get(ability.lower(), 10))

    def _w4_npc_thoughts(self: WorldSession, actor_id: str, actor_name: str) -> tuple[str, str]:
        profile = NPC_THOUGHT_PROFILES.get(actor_id)
        if profile:
            return str(profile["surface"]), str(profile["deep"])
        return (
            f"{actor_name}'s surface thoughts dwell on the immediate business of {self._location().name}.",
            f"Beneath the surface, {actor_name} is cautious and watching how your party acts next.",
        )

    def _w4_sense_thoughts_scan(self: WorldSession) -> list[str]:
        """Detect Thoughts (p. 123): Sense Thoughts within 30 ft (languages/telepathy; blocked by lead)."""
        loc = self._location()
        findings: list[str] = []

        if "container.lead_box" in loc.contains and "container.lead_box" not in self.opened:
            findings.append(
                "A thin sheet of lead encases the sealed burial box here, blocking Detect Thoughts through it."
            )

        npcs = self._w4_living_npcs_here()
        if npcs:
            names = ", ".join(name for _, name in npcs)
            findings.append(f"Thinking creatures here within 30 ft: {names}.")

        adjacent_ids = {ex.to for ex in loc.exits} | {loc.id}
        for enc in self.ir.encounters:
            if enc.id in self.cleared_encounters or enc.location not in adjacent_ids:
                continue
            note = _THINKING_ENCOUNTER_NOTES.get(enc.id)
            if not note:
                # Beasts without languages (dogs, rat swarms) do not register to Detect Thoughts.
                continue
            where = "here" if enc.location == loc.id else f"beyond the passage toward {self._w4_location_label(enc.location)}"
            findings.append(f"Thinking presence {where}: {note}.")

        if not findings:
            findings.append(
                "No other thinking creatures knowing a language register within 30 ft "
                "(mindless beasts without language do not appear)."
            )
        return findings

    # ------------------------------------------------------------------
    # Active exploration buffs, O(1) ticking & Detect Magic auras
    # ------------------------------------------------------------------

    def _w4_enthrall_active_here(self: WorldSession) -> dict | None:
        """Return active Enthrall distraction dict in current location if caster still concentrates."""
        enthralled = self.equipment_state.get("enthralled")
        if not isinstance(enthralled, dict):
            return None
        row = enthralled.get(self.location_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            enthralled.pop(self.location_id, None)
            return None
        caster = self._resource_units().get(row.get("caster_id", ""))
        if caster is None or not is_enthrall_active(caster):
            enthralled.pop(self.location_id, None)
            return None
        if not row.get("affected"):
            return None
        return row

    def _w4_zone_of_truth_active_here(self: WorldSession) -> dict | None:
        """Return active 10-min Zone of Truth dict in current location, if any."""
        zones = self.equipment_state.get("zone_of_truth")
        if not isinstance(zones, dict):
            return None
        row = zones.get(self.location_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            zones.pop(self.location_id, None)
            return None
        return row

    def _w4_social_magic_auras_here(self: WorldSession) -> list[str]:
        """Detect Magic findings for active Batch D effects (Illusory Script, Zone of Truth)."""
        findings: list[str] = []
        scripts = self.equipment_state.get("illusory_scripts")
        if isinstance(scripts, list):
            active_scripts = [
                s for s in scripts
                if isinstance(s, dict) and int(s.get("expires_round", 0)) > self.elapsed_rounds
            ]
            for s in active_scripts:
                findings.append(
                    f"Carried writing: Illusory Script (Illusion) — {s.get('style_label', 'concealed note')}."
                )
        zot = self._w4_zone_of_truth_active_here()
        if zot is not None:
            findings.append(
                "Area: Zone of Truth (Enchantment) fills this space, compelling truthful speech."
            )
        return findings

    def _w4_tick_social_effects(self: WorldSession, rounds: int) -> None:
        """O(1) expiry for 10-day Illusory Script, 24+ hr Animal Messenger, 10-min Zone of Truth & Enthrall."""
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        scripts = self.equipment_state.get("illusory_scripts")
        if isinstance(scripts, list):
            self.equipment_state["illusory_scripts"] = [
                s for s in scripts
                if isinstance(s, dict) and int(s.get("expires_round", 0)) > new_round
            ]
        messengers = self.equipment_state.get("animal_messengers")
        if isinstance(messengers, list):
            kept = []
            for m in messengers:
                if not isinstance(m, dict):
                    continue
                if int(m.get("expires_round", 0)) <= new_round:
                    self._note_learned(
                        f"Animal Messenger bound for {m.get('dest_label', 'its destination')} "
                        "completes its 24-hour errand."
                    )
                else:
                    kept.append(m)
            self.equipment_state["animal_messengers"] = kept
        zones = self.equipment_state.get("zone_of_truth")
        if isinstance(zones, dict):
            for loc_id in [k for k, v in zones.items() if isinstance(v, dict) and int(v.get("expires_round", 0)) <= new_round]:
                zones.pop(loc_id, None)
        enthralled = self.equipment_state.get("enthralled")
        if isinstance(enthralled, dict):
            for loc_id in [k for k, v in enthralled.items() if isinstance(v, dict) and int(v.get("expires_round", 0)) <= new_round]:
                enthralled.pop(loc_id, None)

    def _w4_clear_social_concentration_for(self: WorldSession, caster_id: str) -> None:
        """Clear exploration social records tied to caster's Concentration when it ends."""
        enthralled = self.equipment_state.get("enthralled")
        if isinstance(enthralled, dict):
            for loc_id in [k for k, v in enthralled.items() if isinstance(v, dict) and v.get("caster_id") == caster_id]:
                enthralled.pop(loc_id, None)
        dt_targets = self.equipment_state.get("detect_thoughts_targets")
        if isinstance(dt_targets, dict):
            dt_targets.pop(caster_id, None)

    # ------------------------------------------------------------------
    # Drawer action builder
    # ------------------------------------------------------------------

    def _w4_batch_d_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        """Batch D social, mind & messaging spells in the 'Utility spells' exploration drawer."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

        npcs_here = self._w4_living_npcs_here()
        visited_locs = sorted(self.visited_locations)
        zot_here = self._w4_zone_of_truth_active_here()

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

            # 1. Message (Cantrip, Action, 120 ft, S/M non-Verbal)
            if "message" in granted:
                silenced_reason = (
                    "Magical Silence blocks Message."
                    if "silence" in caster.conditions or "silenced" in caster.conditions
                    else None
                )
                other_heroes = [s for s in self.party_slots if s.id != caster.id and self.party_hp.get(s.id, (0, 0))[0] > 0]
                has_recipient = bool(other_heroes or npcs_here)
                no_target_reason = None if has_recipient else "No other creature within 120 ft to message."
                rows.append(
                    WorldActionView(
                        id=f"spell-message:prompt:{caster.id}",
                        label=f"Message… ({caster.name}, cantrip, 120 ft whisper)",
                        verb="utility_spell",
                        enabled=eligible and not silenced_reason and has_recipient,
                        reason=elig_reason or silenced_reason or no_target_reason,
                    )
                )

            # 2. Illusory Script (L1 slot or 11-min Ritual / Ritual Adept, 10 gp ink consumed, 10 days)
            gold_ok, gold_reason, gold_label = self._w4_gp_afford(ILLUSORY_SCRIPT_COST_GP, "lead-based ink")
            if "illusory_script" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "illusory_script", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-illusory-script:prompt:slot:{caster.id}",
                        label=f"Illusory Script… ({caster.name}, {cost_label}, 1 min, {gold_label})",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and gold_ok,
                        reason=elig_reason or gold_reason or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "illusory_script", slot.record):
                prefix = "Ritual" if "illusory_script" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-illusory-script:prompt:ritual:{caster.id}",
                        label=f"{prefix}: Illusory Script… ({caster.name}, 11 min, {gold_label}, no slot)",
                        verb="utility_spell",
                        enabled=eligible and gold_ok,
                        reason=elig_reason or gold_reason,
                    )
                )

            # 3. Detect Thoughts (L2 slot, Conc 1 min — Sense/Read + Probe Deeper follow-up)
            if is_detect_thoughts_active(caster):
                dc = unit_spell_save_dc(caster, "detect_thoughts")
                for aid, aname in npcs_here:
                    rows.append(
                        WorldActionView(
                            id=f"spell-detect-thoughts:probe:{caster.id}:{aid}",
                            label=f"Probe Deeper: {aname} ({caster.name}, WIS save DC {dc}; target notices)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-thoughts:dismiss:{caster.id}",
                        label=f"End Detect Thoughts ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            elif "detect_thoughts" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "detect_thoughts", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-thoughts:prompt:{caster.id}",
                        label=f"Detect Thoughts… ({caster.name}, {cost_label}, 1 min, Conc)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot,
                        reason=elig_reason or slot_reason,
                    )
                )

            # 4. Enthrall (Bard L2 slot, Conc 1 min — WIS save, -10 Perception -> Stealth/Sleight of Hand Adv)
            if is_enthrall_active(caster):
                rows.append(
                    WorldActionView(
                        id=f"spell-enthrall:dismiss:{caster.id}",
                        label=f"End Enthrall ({caster.name}, distraction active)",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            elif "enthrall" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "enthrall", 2)
                no_npc = None if npcs_here else "No non-hostile listeners here to Enthrall."
                rows.append(
                    WorldActionView(
                        id=f"spell-enthrall:cast:{caster.id}",
                        label=f"Cast Enthrall ({caster.name}, {cost_label}, 1 min, Conc — -10 Perception)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and bool(npcs_here),
                        reason=elig_reason or no_npc or slot_reason,
                    )
                )

            # 5. Zone of Truth (Bard/Cleric/Paladin L2 slot, 10 min no Conc — CHA save + Insight Adv)
            if "zone_of_truth" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "zone_of_truth", 2)
                no_npc = None if npcs_here else "No creatures here to question in a Zone of Truth."
                active_note = " (active here)" if zot_here is not None else ""
                rows.append(
                    WorldActionView(
                        id=f"spell-zone-of-truth:cast:{caster.id}",
                        label=f"Zone of Truth ({caster.name}, {cost_label}, 10 min){active_note}",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and bool(npcs_here),
                        reason=elig_reason or no_npc or slot_reason,
                    )
                )

            # 6. Animal Messenger (Bard/Druid/Ranger L2 slot or 10-min Ritual, 24+ hr)
            no_dest = None if visited_locs else "No visited destination on record."
            if "animal_messenger" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "animal_messenger", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-animal-messenger:prompt:slot:{caster.id}",
                        label=f"Animal Messenger… ({caster.name}, {cost_label}, 24+ hr)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot and bool(visited_locs),
                        reason=elig_reason or no_dest or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "animal_messenger", slot.record):
                prefix = "Ritual" if "animal_messenger" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-animal-messenger:prompt:ritual:{caster.id}",
                        label=f"{prefix}: Animal Messenger… ({caster.name}, 10 min, 24 hr, no slot)",
                        verb="utility_spell",
                        enabled=eligible and bool(visited_locs),
                        reason=elig_reason or no_dest,
                    )
                )

        return rows

    # ------------------------------------------------------------------
    # Sticky two-step prompt view (reuses WorldPromptView)
    # ------------------------------------------------------------------

    def _w4_batch_d_prompt_view(self: WorldSession) -> WorldPromptView | None:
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

        if kind == "message_recipient":
            options: list[WorldActionView] = []
            for slot in self.party_slots:
                if slot.id == uid or self.party_hp.get(slot.id, (0, 0))[0] <= 0:
                    continue
                options.append(
                    WorldActionView(
                        id=f"spell-message-stage:{uid}:party:{slot.id}",
                        label=f"Whisper to ally: {slot.name}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            for aid, aname in self._w4_living_npcs_here():
                options.append(
                    WorldActionView(
                        id=f"spell-message-stage:{uid}:npc:{aid}",
                        label=f"Whisper to {aname}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            if not options:
                self._utility_prompt = None
                return None
            return WorldPromptView(
                id=f"message_recipient:{uid}",
                title=f"Message — {caster.name}",
                description=(
                    "Point toward a creature within 120 ft and whisper a private message "
                    "(S, M — non-Verbal; recipient may reply in a whisper). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "message_text":
            target_label = prompt.get("target_label", "the recipient")
            target_kind = prompt.get("target_kind", "party")
            target_id = prompt.get("target_id", "")
            return WorldPromptView(
                id=f"message_text:{uid}:{target_id}",
                title=f"Message to {target_label} — {caster.name}",
                description="Choose a whispered message (only the target hears it). Cancel spends nothing.",
                options=[
                    WorldActionView(
                        id=f"spell-message-send:{uid}:{target_kind}:{target_id}:{tid}",
                        label=f"{title}: \"{text}\"",
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for tid, title, text in MESSAGE_TEMPLATES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "illusory_script":
            _, gold_label = self._w4_gp_cost_info(ILLUSORY_SCRIPT_COST_GP)
            cost_desc = (
                f"11-min Ritual, {gold_label} ink, no slot"
                if mode == "ritual"
                else f"L1 slot, 1 min, {gold_label} ink"
            )
            return WorldPromptView(
                id=f"illusory_script:{mode}:{uid}",
                title=f"Illusory Script — {caster.name}",
                description=(
                    f"Write concealed party notes for 10 days ({cost_desc}; non-Verbal; radiates "
                    "Illusion to Detect Magic). Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-illusory-script-pick:{mode}:{uid}:{sid}",
                        label=slabel,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for sid, slabel, _summary in ILLUSORY_SCRIPT_STYLES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "detect_thoughts":
            options = [
                WorldActionView(
                    id=f"spell-detect-thoughts-pick:{uid}:sense:area",
                    label="Sense Thoughts (30 ft) — detect nearby thinking creatures knowing a language",
                    verb="utility_prompt",
                    enabled=True,
                )
            ]
            for aid, aname in self._w4_living_npcs_here():
                options.append(
                    WorldActionView(
                        id=f"spell-detect-thoughts-pick:{uid}:read:{aid}",
                        label=f"Read Surface Thoughts: {aname} (unlocks Probe Deeper WIS save)",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            return WorldPromptView(
                id=f"detect_thoughts:{uid}",
                title=f"Detect Thoughts — {caster.name}",
                description=(
                    "Choose Sense Thoughts (30 ft perimeter, blocked by lead) or Read Surface Thoughts "
                    "(L2 slot, Concentration up to 1 min). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "animal_messenger_dest":
            cost_desc = "10-min Ritual, 24 hr, no slot" if mode == "ritual" else "L2+ slot, 24+ hr"
            visited = sorted(self.visited_locations)
            if not visited:
                self._utility_prompt = None
                return None
            return WorldPromptView(
                id=f"animal_messenger_dest:{mode}:{uid}",
                title=f"Animal Messenger — {caster.name}",
                description=(
                    f"Choose a visited location for the Tiny CR 0 Beast courier ({cost_desc}; "
                    "CHA save vs your Spell Save DC). Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-animal-messenger-stage:{mode}:{uid}:{loc_id}",
                        label=f"Send courier to {self._w4_location_label(loc_id)}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for loc_id in visited
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "animal_messenger_text":
            dest_id = prompt.get("dest_id", "")
            dest_label = self._w4_location_label(dest_id)
            return WorldPromptView(
                id=f"animal_messenger_text:{mode}:{uid}:{dest_id}",
                title=f"Animal Messenger to {dest_label} — {caster.name}",
                description=(
                    "Choose a spoken message (≤25 words) for the Tiny Beast to deliver. "
                    "Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-animal-messenger-send:{mode}:{uid}:{dest_id}:{did}",
                        label=f"{title}: \"{msg}\"",
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for did, title, msg in ANIMAL_MESSENGER_DISPATCHES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        return None

    # ------------------------------------------------------------------
    # Action dispatcher for Batch D
    # ------------------------------------------------------------------

    def _w4_batch_d_action(self: WorldSession, action_id: str) -> bool:
        """Handle Batch D exploration actions. Returns True if handled."""
        units = self._resource_units()

        # 1. Message (Cantrip, Action, 120 ft, S/M non-Verbal)
        if action_id.startswith("spell-message:prompt:"):
            uid = action_id.removeprefix("spell-message:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "message" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Message right now.")
            if "silence" in caster.conditions or "silenced" in caster.conditions:
                raise ValueError("Magical Silence blocks Message.")
            self._utility_prompt = {"kind": "message_recipient", "caster_id": uid, "mode": "cantrip"}
            return True

        if action_id.startswith("spell-message-stage:"):
            _, uid, target_kind, target_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "message" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Message right now.")
            if target_kind == "party":
                target_slot = next((s for s in self.party_slots if s.id == target_id), None)
                target_label = target_slot.name if target_slot else target_id
            else:
                npcs = dict(self._w4_living_npcs_here())
                if target_id not in npcs:
                    raise ValueError("That recipient is not within range.")
                target_label = npcs[target_id]
            self._utility_prompt = {
                "kind": "message_text",
                "caster_id": uid,
                "mode": "cantrip",
                "target_kind": target_kind,
                "target_id": target_id,
                "target_label": target_label,
            }
            return True

        if action_id.startswith("spell-message-send:"):
            _, uid, target_kind, target_id, template_id = action_id.split(":", 4)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "message" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Message right now.")
            if "silence" in caster.conditions or "silenced" in caster.conditions:
                raise ValueError("Magical Silence blocks Message.")
            tmpl = next((t for t in MESSAGE_TEMPLATES if t[0] == template_id), None)
            if tmpl is None:
                raise ValueError("Choose a valid Message template.")
            if target_kind == "party":
                target_slot = next((s for s in self.party_slots if s.id == target_id), None)
                if target_slot is None:
                    raise ValueError("That ally is unavailable.")
                target_label = target_slot.name
                reply = f"{target_label} whispers back quietly: \"Heard and understood.\""
            else:
                npcs = dict(self._w4_living_npcs_here())
                if target_id not in npcs:
                    raise ValueError("That recipient is not within range.")
                target_label = npcs[target_id]
                reply = f"{target_label} glances around at the sudden whisper and murmurs back under their breath."
            self._utility_prompt = None
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Message (non-Verbal, 120 ft) to {target_label}: "
                f"\"{tmpl[2]}\" {reply}"
            )
            return True

        # 2. Illusory Script (L1 slot or 11-min Ritual / Ritual Adept, 10 gp ink, 10 days)
        if action_id.startswith("spell-illusory-script:prompt:"):
            _, _, mode, uid = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Illusory Script right now.")
            ok_gold, gold_reason, _ = self._w4_gp_afford(ILLUSORY_SCRIPT_COST_GP, "lead-based ink")
            if not ok_gold:
                raise ValueError(gold_reason or "Not enough funds for Illusory Script's ink.")
            if mode == "slot":
                if "illusory_script" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Illusory Script prepared.")
                ok, reason, _ = self._w4_slot_status(caster, "illusory_script", 1)
                if not ok:
                    raise ValueError(reason or "No level 1+ spell slot remaining.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "illusory_script", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Illusory Script as a Ritual.")
            else:
                raise ValueError("Invalid Illusory Script mode.")
            self._utility_prompt = {"kind": "illusory_script", "caster_id": uid, "mode": mode}
            return True

        if action_id.startswith("spell-illusory-script-pick:"):
            _, mode, uid, style_id = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Illusory Script right now.")
            style = next((s for s in ILLUSORY_SCRIPT_STYLES if s[0] == style_id), None)
            if style is None:
                raise ValueError("Choose a valid Illusory Script style.")
            self._utility_prompt = None
            if mode == "slot":
                if "illusory_script" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Illusory Script prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "illusory_script", 1)
                elapsed = ONE_MINUTE_ROUNDS
            elif mode == "ritual":
                if not can_cast_ritual(caster, "illusory_script", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Illusory Script as a Ritual.")
                cost_note = "11-minute Ritual, no slot"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Illusory Script mode.")
            gold_note = self._w4_gp_spend(ILLUSORY_SCRIPT_COST_GP, "lead-based ink")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Illusory Script completes.")
                return True
            scripts = self.equipment_state.setdefault("illusory_scripts", [])
            scripts.append({
                "caster_id": caster.id,
                "caster_name": caster.name,
                "style_id": style[0],
                "style_label": style[1],
                "summary": style[2],
                "expires_round": self.elapsed_rounds + TEN_DAYS_ROUNDS,
            })
            self._note_learned(
                f"{caster.name} writes an Illusory Script ({cost_note}, {gold_note} ink consumed, 10 days): "
                f"{style[2]} (Radiates Illusion to Detect Magic.)"
            )
            return True

        # 3. Detect Thoughts (L2 slot, Conc 1 min, Sense / Read / Probe Deeper)
        if action_id.startswith("spell-detect-thoughts:dismiss:"):
            uid = action_id.removeprefix("spell-detect-thoughts:dismiss:")
            caster = units.get(uid)
            if caster and is_detect_thoughts_active(caster):
                self._w4_end_concentration(caster)
                self._note_learned(f"{caster.name} ends Detect Thoughts.")
                return True
            raise ValueError("Detect Thoughts is not active.")

        if action_id.startswith("spell-detect-thoughts:prompt:"):
            uid = action_id.removeprefix("spell-detect-thoughts:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "detect_thoughts" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Detect Thoughts right now.")
            ok_slot, slot_reason, _ = self._w4_slot_status(caster, "detect_thoughts", 2)
            if not ok_slot:
                raise ValueError(slot_reason or "No level 2+ spell slot remaining.")
            self._utility_prompt = {"kind": "detect_thoughts", "caster_id": uid, "mode": "slot"}
            return True

        if action_id.startswith("spell-detect-thoughts-pick:"):
            _, uid, submode, target_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "detect_thoughts" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Detect Thoughts right now.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "detect_thoughts", 2)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 2
            self._w4_end_concentration(caster)
            self._elapse(1)
            caster.concentrating_ability = "detect_thoughts"
            caster.concentration_rounds_left = ONE_MINUTE_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_social_status(
                caster,
                caster,
                "detect_thoughts",
                ["detect_thoughts"],
                rounds=ONE_MINUTE_ROUNDS,
                concentration=True,
                slot=slot_rank,
            )
            if submode == "sense":
                findings = self._w4_sense_thoughts_scan()
                self._note_learned(
                    f"{caster.name} casts Detect Thoughts — Sense Thoughts ({cost_note}, 1 min Conc): "
                    + " ".join(findings)
                )
                return True
            if submode == "read":
                npcs = dict(self._w4_living_npcs_here())
                if target_id not in npcs:
                    raise ValueError("That creature is no longer within 30 ft.")
                aname = npcs[target_id]
                surface, _ = self._w4_npc_thoughts(target_id, aname)
                dt_targets = self.equipment_state.setdefault("detect_thoughts_targets", {})
                dt_targets[caster.id] = target_id
                self._note_learned(
                    f"{caster.name} casts Detect Thoughts — Read Surface Thoughts on {aname} "
                    f"({cost_note}, 1 min Conc): {surface} "
                    "(You may now Probe Deeper via the Utility spells drawer; probing triggers a WIS save and the target notices.)"
                )
                return True
            raise ValueError("Invalid Detect Thoughts mode.")

        if action_id.startswith("spell-detect-thoughts:probe:"):
            _, _, uid, actor_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or not is_detect_thoughts_active(caster):
                raise ValueError("Cast Detect Thoughts before probing deeper.")
            npcs = dict(self._w4_living_npcs_here())
            if actor_id not in npcs:
                raise ValueError("That creature is not within 30 ft to probe.")
            aname = npcs[actor_id]
            dc = unit_spell_save_dc(caster, "detect_thoughts")
            save = resolve_save(self.dice, score=self._w4_npc_score(actor_id, "wis"), dc=dc, ability="WIS")
            self._elapse(1)
            _, deep = self._w4_npc_thoughts(actor_id, aname)
            if save.success:
                self._w4_end_concentration(caster)
                self._note_learned(
                    f"{caster.name} probes deeper into {aname}'s mind — WIS save "
                    f"{save.d20}{save.modifier:+d} = {save.total} vs DC {dc} (success): "
                    f"{aname} shuts out the intrusion, Detect Thoughts ends, and {aname} knows you probed their mind."
                )
            else:
                self._note_learned(
                    f"{caster.name} probes deeper into {aname}'s mind — WIS save "
                    f"{save.d20}{save.modifier:+d} = {save.total} vs DC {dc} (fail): "
                    f"{deep} ({aname} notices you probing into their mind.)"
                )
            return True

        # 4. Enthrall (Bard L2 slot, Conc 1 min, WIS save, -10 Perception)
        if action_id.startswith("spell-enthrall:dismiss:"):
            uid = action_id.removeprefix("spell-enthrall:dismiss:")
            caster = units.get(uid)
            if caster and is_enthrall_active(caster):
                self._w4_end_concentration(caster)
                self._note_learned(f"{caster.name} stops speaking and ends Enthrall.")
                return True
            raise ValueError("Enthrall is not active.")

        if action_id.startswith("spell-enthrall:cast:"):
            uid = action_id.removeprefix("spell-enthrall:cast:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "enthrall" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Enthrall right now.")
            npcs = self._w4_living_npcs_here()
            if not npcs:
                raise ValueError("No non-hostile listeners here to Enthrall.")
            cost_note = self._w4_spend_slot_or_free(caster, "enthrall", 2)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 2
            self._w4_end_concentration(caster)
            self._elapse(1)
            dc = unit_spell_save_dc(caster, "enthrall")
            affected: list[str] = []
            resisted: list[str] = []
            for aid, aname in npcs:
                save = resolve_save(self.dice, score=self._w4_npc_score(aid, "wis"), dc=dc, ability="WIS")
                if save.success:
                    resisted.append(f"{aname} (WIS {save.total} vs DC {dc}: resists)")
                else:
                    affected.append(f"{aname} (WIS {save.total} vs DC {dc}: enthralled, -10 Perception)")
            caster.concentrating_ability = "enthrall"
            caster.concentration_rounds_left = ONE_MINUTE_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_social_status(
                caster,
                caster,
                "enthrall",
                ["enthrall"],
                rounds=ONE_MINUTE_ROUNDS,
                concentration=True,
                slot=slot_rank,
            )
            enthralled = self.equipment_state.setdefault("enthralled", {})
            enthralled[self.location_id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "affected": affected,
                "expires_round": self.elapsed_rounds + ONE_MINUTE_ROUNDS,
            }
            summary = "; ".join(affected + resisted)
            bonus_note = (
                " Party gains Advantage on Stealth and Sleight of Hand checks here while Concentration holds."
                if affected
                else " No listener was distracted."
            )
            self._note_learned(
                f"{caster.name} casts Enthrall ({cost_note}, 1 min Conc): {summary}.{bonus_note}"
            )
            return True

        # 5. Zone of Truth (Bard/Cleric/Paladin L2 slot, 10 min no Conc, CHA save)
        if action_id.startswith("spell-zone-of-truth:cast:"):
            uid = action_id.removeprefix("spell-zone-of-truth:cast:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "zone_of_truth" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Zone of Truth right now.")
            npcs = self._w4_living_npcs_here()
            if not npcs:
                raise ValueError("No creatures here to question in a Zone of Truth.")
            cost_note = self._w4_spend_slot_or_free(caster, "zone_of_truth", 2)
            self._elapse(1)
            dc = unit_spell_save_dc(caster, "zone_of_truth")
            bound: list[str] = []
            resisted: list[str] = []
            for aid, aname in npcs:
                save = resolve_save(self.dice, score=self._w4_npc_score(aid, "cha"), dc=dc, ability="CHA")
                if save.success:
                    resisted.append(f"{aname} succeeded (CHA {save.total} vs DC {dc})")
                else:
                    bound.append(f"{aname} failed (CHA {save.total} vs DC {dc} — cannot speak a deliberate lie)")
            zones = self.equipment_state.setdefault("zone_of_truth", {})
            zones[self.location_id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "bound": bound,
                "resisted": resisted,
                "expires_round": self.elapsed_rounds + TEN_MINUTES_ROUNDS,
            }
            summary = "; ".join(bound + resisted)
            adv_note = (
                " Party gains Advantage on Insight checks here for 10 minutes (radiates Enchantment)."
                if bound
                else " Every creature resisted, though you know each save result (radiates Enchantment for 10 minutes)."
            )
            self._note_learned(
                f"{caster.name} casts Zone of Truth ({cost_note}, 10 min, 15-ft Sphere): {summary}.{adv_note}"
            )
            return True

        # 6. Animal Messenger (Bard/Druid/Ranger L2 slot or 10-min Ritual, 24+ hr, CHA save)
        if action_id.startswith("spell-animal-messenger:prompt:"):
            _, _, mode, uid = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Animal Messenger right now.")
            if mode == "slot":
                if "animal_messenger" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Animal Messenger prepared.")
                ok, reason, _ = self._w4_slot_status(caster, "animal_messenger", 2)
                if not ok:
                    raise ValueError(reason or "No level 2+ spell slot remaining.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "animal_messenger", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Animal Messenger as a Ritual.")
            else:
                raise ValueError("Invalid Animal Messenger mode.")
            self._utility_prompt = {"kind": "animal_messenger_dest", "caster_id": uid, "mode": mode}
            return True

        if action_id.startswith("spell-animal-messenger-stage:"):
            _, mode, uid, dest_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Animal Messenger right now.")
            if dest_id not in self.visited_locations:
                raise ValueError("Animal Messenger can only travel to a location you have visited.")
            self._utility_prompt = {
                "kind": "animal_messenger_text",
                "caster_id": uid,
                "mode": mode,
                "dest_id": dest_id,
            }
            return True

        if action_id.startswith("spell-animal-messenger-send:"):
            _, mode, uid, dest_id, dispatch_id = action_id.split(":", 4)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Animal Messenger right now.")
            if dest_id not in self.visited_locations:
                raise ValueError("Animal Messenger can only travel to a location you have visited.")
            dispatch = next((d for d in ANIMAL_MESSENGER_DISPATCHES if d[0] == dispatch_id), None)
            if dispatch is None:
                raise ValueError("Choose a valid Animal Messenger dispatch.")
            self._utility_prompt = None
            slot_rank = 2
            if mode == "slot":
                if "animal_messenger" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Animal Messenger prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "animal_messenger", 2)
                if cost_note.startswith("L") and cost_note[1:2].isdigit():
                    slot_rank = int(cost_note[1])
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "animal_messenger", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Animal Messenger as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Animal Messenger mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Animal Messenger completes.")
                return True
            # SRD 5.2 p. 108: Tiny CR 0 Beast (e.g. songbird/sparrow, CHA 4 -> -3) makes CHA save.
            dc = unit_spell_save_dc(caster, "animal_messenger")
            save = resolve_save(self.dice, score=4, dc=dc, ability="CHA")
            dest_label = self._w4_location_label(dest_id)
            extra_slots = max(0, slot_rank - 2)
            duration_hours = 24 + 48 * extra_slots
            duration_rounds = TWENTY_FOUR_HOURS_ROUNDS + FORTY_EIGHT_HOURS_ROUNDS * extra_slots
            if save.success:
                self._note_learned(
                    f"{caster.name} casts Animal Messenger ({cost_note}) offering a morsel of food — "
                    f"the Tiny CR 0 songbird passes its CHA save ({save.d20}{save.modifier:+d} = {save.total} vs DC {dc}) "
                    "and flutters away without carrying the message."
                )
            else:
                messengers = self.equipment_state.setdefault("animal_messengers", [])
                messengers.append({
                    "caster_id": caster.id,
                    "caster_name": caster.name,
                    "dest_id": dest_id,
                    "dest_label": dest_label,
                    "dispatch_title": dispatch[1],
                    "message": dispatch[2],
                    "duration_hours": duration_hours,
                    "expires_round": self.elapsed_rounds + duration_rounds,
                })
                self._note_learned(
                    f"{caster.name} casts Animal Messenger ({cost_note}, {duration_hours} hr) — "
                    f"a Tiny CR 0 songbird fails its CHA save ({save.d20}{save.modifier:+d} = {save.total} vs DC {dc}) "
                    f"and wings toward {dest_label} with your message: \"{dispatch[2]}\""
                )
            return True

        return False
