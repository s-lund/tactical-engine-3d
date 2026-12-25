"""Exploration consumers & two-step prompts for W4 Batch E (4 sensory & illusion spells).

Canonical rules: Spell Descriptions (Disguise Self p. 124, Elementalism p. 127,
Minor Illusion pp. 149–150, Silent Image p. 162), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.abilities import unit_spell_save_dc
from srd.checks import resolve_ability_check
from srd.status import remove_status, sync_status
from srd.w4_illusion import (
    DISGUISE_SELF_PERSONAS,
    ELEMENTALISM_MODES,
    MINOR_ILLUSION_MODES,
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    SILENT_IMAGE_FORMS,
    TEN_MINUTES_ROUNDS,
    is_disguise_self_active,
    is_silent_image_active,
)
from srd.w4_utility import unit_ability_ids_readonly as granted_ability_ids_for

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_illusion_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 1,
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


class W4IllusionWorld:
    # ------------------------------------------------------------------
    # Active exploration buffs, O(1) ticking & Detect Magic auras
    # ------------------------------------------------------------------

    def _w4_minor_illusion_active_here(self: WorldSession) -> dict | None:
        """Return active 1-min Minor Illusion in current location if not fully discerned."""
        illusions = self.equipment_state.get("minor_illusions")
        if not isinstance(illusions, dict):
            return None
        for cid in list(illusions):
            row = illusions.get(cid)
            if not isinstance(row, dict) or int(row.get("expires_round", 0)) <= self.elapsed_rounds:
                illusions.pop(cid, None)
                continue
            if row.get("location_id") == self.location_id and not row.get("fully_discerned"):
                return row
        return None

    def _w4_silent_image_active_here(self: WorldSession) -> dict | None:
        """Return active 10-min Silent Image in current location while caster still concentrates."""
        images = self.equipment_state.get("silent_images")
        if not isinstance(images, dict):
            return None
        units = self._resource_units()
        for cid in list(images):
            row = images.get(cid)
            if not isinstance(row, dict) or int(row.get("expires_round", 0)) <= self.elapsed_rounds:
                images.pop(cid, None)
                continue
            caster = units.get(cid)
            if caster is None or not is_silent_image_active(caster):
                images.pop(cid, None)
                continue
            if row.get("location_id") == self.location_id and not row.get("fully_discerned"):
                return row
        return None

    def _w4_disguise_active_for(self: WorldSession, actor) -> dict | None:
        """Return active 1-hr Disguise Self dict for an actor if not expired."""
        uid = getattr(actor, "id", None)
        if not uid:
            return None
        disguises = self.equipment_state.get("disguises")
        if not isinstance(disguises, dict):
            return None
        row = disguises.get(uid)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            disguises.pop(uid, None)
            return None
        unit = self._resource_units().get(uid)
        if unit is not None and not is_disguise_self_active(unit):
            disguises.pop(uid, None)
            return None
        return row

    def _w4_illusion_magic_auras_here(self: WorldSession) -> list[str]:
        """Detect Magic findings for active Batch E illusions and Elementalism sculpts."""
        findings: list[str] = []
        disguises = self.equipment_state.get("disguises")
        if isinstance(disguises, dict):
            for uid, row in disguises.items():
                if isinstance(row, dict) and int(row.get("expires_round", 0)) > self.elapsed_rounds:
                    findings.append(
                        f"{row.get('caster_name', uid)}: Disguise Self (Illusion — {row.get('persona_label', 'disguised')})."
                    )
        alters = self.equipment_state.get("alter_self_appearances")
        if isinstance(alters, dict):
            for uid, row in alters.items():
                if isinstance(row, dict) and int(row.get("expires_round", 0)) > self.elapsed_rounds:
                    findings.append(
                        f"{row.get('caster_name', uid)}: Alter Self (Transmutation — {row.get('persona_label', 'altered appearance')})."
                    )
        illusions = self.equipment_state.get("minor_illusions")
        if isinstance(illusions, dict):
            for row in illusions.values():
                if (
                    isinstance(row, dict)
                    and row.get("location_id") == self.location_id
                    and int(row.get("expires_round", 0)) > self.elapsed_rounds
                ):
                    findings.append(
                        f"Area: Minor Illusion (Illusion — {row.get('mode_label', 'sensory illusion')})."
                    )
        images = self.equipment_state.get("silent_images")
        if isinstance(images, dict):
            for row in images.values():
                if (
                    isinstance(row, dict)
                    and row.get("location_id") == self.location_id
                    and int(row.get("expires_round", 0)) > self.elapsed_rounds
                ):
                    findings.append(
                        f"Area: Silent Image (Illusion — 15-ft Cube: {row.get('form_label', 'visual phantom')})."
                    )
        sculpts = self.equipment_state.get("elemental_sculpts")
        if isinstance(sculpts, list):
            for s in sculpts:
                if (
                    isinstance(s, dict)
                    and s.get("location_id") == self.location_id
                    and int(s.get("expires_round", 0)) > self.elapsed_rounds
                ):
                    findings.append(
                        "Object: Elementalism Sculpt Element (Transmutation — 1-ft shaped element)."
                    )
        return findings

    def _w4_tick_illusion_effects(self: WorldSession, rounds: int) -> None:
        """O(1) expiry for Elementalism sculpts (1 hr), Minor Illusion (1 min), Disguise Self (1 hr), Silent Image (10 min)."""
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        sculpts = self.equipment_state.get("elemental_sculpts")
        if isinstance(sculpts, list):
            self.equipment_state["elemental_sculpts"] = [
                s for s in sculpts
                if isinstance(s, dict) and int(s.get("expires_round", 0)) > new_round
            ]
        disguise_expired = False
        for key in ("minor_illusions", "disguises", "silent_images", "alter_self_appearances"):
            bag = self.equipment_state.get(key)
            if isinstance(bag, dict):
                for cid in [
                    k for k, v in bag.items()
                    if not isinstance(v, dict) or int(v.get("expires_round", 0)) <= new_round
                ]:
                    bag.pop(cid, None)
                    if key in {"disguises", "alter_self_appearances"}:
                        disguise_expired = True
        if disguise_expired and hasattr(self, "_reaction_reset_on"):
            self._reaction_reset_on("disguise_ended")

    def _w4_clear_illusion_concentration_for(self: WorldSession, caster_id: str) -> None:
        """Clear exploration Silent Image & Alter Self when caster ends/loses Concentration."""
        images = self.equipment_state.get("silent_images")
        if isinstance(images, dict):
            images.pop(caster_id, None)
        alters = self.equipment_state.get("alter_self_appearances")
        if isinstance(alters, dict) and caster_id in alters:
            alters.pop(caster_id, None)
            if hasattr(self, "_reaction_reset_on"):
                self._reaction_reset_on("disguise_ended")

    # ------------------------------------------------------------------
    # Light drawer action builder (Elementalism Beckon Fire lights held torches)
    # ------------------------------------------------------------------

    def _w4_batch_e_light_actions(self: WorldSession) -> list[WorldActionView]:
        """Elementalism (p. 127) Beckon Fire: light held unlit Torches without a tinderbox (light only, never snuff)."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        from srd.carried_light import held, quantity
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

        rows: list[WorldActionView] = []
        units = self._resource_units()
        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            granted = granted_ability_ids_for(caster)
            if "elementalism" not in granted:
                continue
            eligible = self._w4_caster_eligible(caster)
            reason = (
                None
                if eligible
                else (UNTRAINED_ARMOR_CAST_REASON if unit_untrained_armor(caster) else "This hero cannot cast spells now.")
            )
            for bearer_slot in self.party_slots:
                rec = bearer_slot.record
                if (
                    rec is None
                    or self.party_hp[bearer_slot.id][0] <= 0
                    or quantity(rec, "torch") <= 0
                    or "torch" not in held(rec)
                ):
                    continue
                if not rec.light_state.get("lit"):
                    rows.append(
                        WorldActionView(
                            id=f"spell-elementalism:ignite:{caster.id}:{bearer_slot.id}",
                            label=f"Light {bearer_slot.name}'s Torch with Elementalism ({caster.name}, Beckon Fire)",
                            verb="light",
                            enabled=eligible,
                            reason=reason,
                        )
                    )
        return rows

    # ------------------------------------------------------------------
    # Utility spells drawer action builder
    # ------------------------------------------------------------------

    def _w4_batch_e_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        """Batch E sensory & illusion spells in the 'Utility spells' exploration drawer."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

        rows: list[WorldActionView] = []
        units = self._resource_units()
        illusions = self.equipment_state.get("minor_illusions") or {}
        images = self.equipment_state.get("silent_images") or {}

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

            # 1. Elementalism (Cantrip, Action, 30 ft, V/S)
            if "elementalism" in granted:
                rows.append(
                    WorldActionView(
                        id=f"spell-elementalism:prompt:{caster.id}",
                        label=f"Elementalism… ({caster.name}, cantrip, 30 ft)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 2. Minor Illusion (Cantrip, Action, 30 ft, S/M non-Verbal, 1 min no Conc)
            if "minor_illusion" in granted:
                rows.append(
                    WorldActionView(
                        id=f"spell-minor-illusion:prompt:{caster.id}",
                        label=f"Minor Illusion… ({caster.name}, cantrip, 30 ft, S/M)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )
                active_mi = illusions.get(caster.id) if isinstance(illusions, dict) else None
                if isinstance(active_mi, dict) and int(active_mi.get("expires_round", 0)) > self.elapsed_rounds:
                    rows.append(
                        WorldActionView(
                            id=f"spell-minor-illusion:dismiss:{caster.id}",
                            label=f"Dismiss Minor Illusion ({caster.name})",
                            verb="utility_spell",
                            enabled=True,
                        )
                    )

            # 3. Disguise Self (L1 slot / Magic Initiate free cast, 1 hr, no Conc)
            if "disguise_self" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "disguise_self", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-disguise-self:prompt:{caster.id}",
                        label=f"Disguise Self… ({caster.name}, {cost_label}, 1 hr)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot,
                        reason=elig_reason or slot_reason,
                    )
                )
            if self._w4_disguise_active_for(caster) is not None:
                rows.append(
                    WorldActionView(
                        id=f"spell-disguise-self:dismiss:{caster.id}",
                        label=f"Drop Disguise Self ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )

            # 3b. Alter Self: Change Appearance (L2 slot, Conc 1 hr — physical transformation, SRD p. 107)
            if "alter_self" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "alter_self", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-alter-self:prompt:{caster.id}",
                        label=f"Alter Self: Change Appearance… ({caster.name}, {cost_label}, 1 hr, Conc)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot,
                        reason=elig_reason or slot_reason,
                    )
                )
            if self._w4_alter_self_active_for(caster) is not None:
                rows.append(
                    WorldActionView(
                        id=f"spell-alter-self:dismiss:{caster.id}",
                        label=f"End Alter Self ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )

            # 4. Silent Image (L1 slot / Magic Initiate free cast, 60 ft, 15-ft Cube, Conc 10 min)
            if "silent_image" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "silent_image", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-silent-image:prompt:{caster.id}",
                        label=f"Silent Image… ({caster.name}, {cost_label}, 10 min, Conc)",
                        verb="utility_spell",
                        enabled=eligible and ok_slot,
                        reason=elig_reason or slot_reason,
                    )
                )
            active_si = images.get(caster.id) if isinstance(images, dict) else None
            if (
                isinstance(active_si, dict)
                and int(active_si.get("expires_round", 0)) > self.elapsed_rounds
                and is_silent_image_active(caster)
            ):
                rows.append(
                    WorldActionView(
                        id=f"spell-silent-image:move:{caster.id}",
                        label=f"Move Silent Image ({caster.name}, Magic action, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-silent-image:dismiss:{caster.id}",
                        label=f"End Silent Image ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )

        return rows

    # ------------------------------------------------------------------
    # Sticky two-step exploration prompts (zero-spend Cancel)
    # ------------------------------------------------------------------

    def _w4_batch_e_prompt_view(self: WorldSession) -> WorldPromptView | None:
        prompt = self._utility_prompt
        if not prompt or self.mode != "explore" or self.dialogue_node:
            return None
        kind = prompt.get("kind")
        uid = prompt.get("caster_id", "")
        caster = self._resource_units().get(uid)
        if caster is None:
            return None

        if kind == "elementalism":
            return WorldPromptView(
                id=f"elementalism:{uid}",
                title=f"Elementalism — {caster.name}",
                description=(
                    "Choose one elemental effect within 30 ft (SRD 5.2 p. 127; "
                    "Beckon Fire can also light held torches in Light and supplies). "
                    "Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-elementalism-cast:{uid}:{mode_id}",
                        label=mode_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for mode_id, mode_label, _ in ELEMENTALISM_MODES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "minor_illusion":
            dc = unit_spell_save_dc(caster, "minor_illusion")
            return WorldPromptView(
                id=f"minor_illusion:{uid}",
                title=f"Minor Illusion — {caster.name}",
                description=(
                    f"Create a 1-minute illusory sound or 5-ft-Cube object within 30 ft "
                    f"(non-Verbal S/M, no Concentration; Study Investigation DC {dc}). "
                    "Recasting replaces your prior Minor Illusion. Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-minor-illusion-cast:{uid}:{mode_id}",
                        label=mode_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for mode_id, mode_label, _ in MINOR_ILLUSION_MODES
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "disguise_self":
            dc = unit_spell_save_dc(caster, "disguise_self")
            return WorldPromptView(
                id=f"disguise_self:{uid}",
                title=f"Disguise Self — {caster.name}",
                description=(
                    f"Choose a 1-hour illusory disguise (same limb arrangement, ±1 ft height, "
                    f"no Concentration; Study Investigation DC {dc}). Grants Advantage on "
                    "Deception and Performance checks while disguised. Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-disguise-self-cast:{uid}:{persona_id}",
                        label=persona_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for persona_id, persona_label, _ in DISGUISE_SELF_PERSONAS
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "alter_self":
            return WorldPromptView(
                id=f"alter_self:{uid}",
                title=f"Alter Self: Change Appearance — {caster.name}",
                description=(
                    "Physically reshape your appearance for up to 1 hour (Concentration, SRD 5.2 p. 107). "
                    "Unlike Disguise Self, this is not an illusion and cannot be pierced by Investigation alone; "
                    "witnesses instead rely on Insight against your Deception. Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-alter-self-cast:{uid}:{persona_id}",
                        label=persona_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for persona_id, persona_label, _ in DISGUISE_SELF_PERSONAS
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "silent_image":
            dc = unit_spell_save_dc(caster, "silent_image")
            return WorldPromptView(
                id=f"silent_image:{uid}",
                title=f"Silent Image — {caster.name}",
                description=(
                    f"Project a purely visual 15-ft-Cube illusion within 60 ft "
                    f"(Concentration, up to 10 minutes; Study Investigation DC {dc}). "
                    "Move it later as a Magic action without spending a slot. Cancel spends nothing."
                ),
                options=[
                    WorldActionView(
                        id=f"spell-silent-image-cast:{uid}:{form_id}",
                        label=form_label,
                        verb="utility_prompt",
                        enabled=True,
                    )
                    for form_id, form_label, _ in SILENT_IMAGE_FORMS
                ],
                cancel_action_id="spell-prompt:cancel",
            )

        return None

    # ------------------------------------------------------------------
    # Action dispatcher
    # ------------------------------------------------------------------

    def _w4_batch_e_action(self: WorldSession, action_id: str) -> bool:
        units = self._resource_units()

        # 1a. Elementalism Beckon Fire — light held torch (Light drawer)
        if action_id.startswith("spell-elementalism:ignite:"):
            _, _, uid, bearer_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "elementalism" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Elementalism right now.")
            bearer_slot = next((s for s in self.party_slots if s.id == bearer_id), None)
            if bearer_slot is None or bearer_slot.record is None or self.party_hp[bearer_id][0] <= 0:
                raise ValueError("No eligible living torch-bearer selected.")
            from srd.carried_light import held, quantity

            rec = bearer_slot.record
            if quantity(rec, "torch") <= 0 or "torch" not in held(rec):
                raise ValueError(f"{bearer_slot.name} is not holding a Torch.")
            if rec.light_state.get("lit"):
                raise ValueError(f"{bearer_slot.name} already has a lit light source.")
            fuel = rec.light_state.setdefault("fuel", {})
            if not fuel.get("torch", 0):
                fuel["torch"] = 600
            rec.light_state["lit"] = "torch"
            self._elapse(1)
            self._sync_lights(refresh_stats=True)
            self._note_learned(
                f"{caster.name} casts Elementalism (Beckon Fire) and lights {bearer_slot.name}'s Torch "
                "with harmless embers — no tinderbox needed."
            )
            return True

        # 1b. Elementalism — open sticky prompt
        if action_id.startswith("spell-elementalism:prompt:"):
            uid = action_id.removeprefix("spell-elementalism:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "elementalism" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Elementalism right now.")
            self._utility_prompt = {"kind": "elementalism", "caster_id": uid}
            return True

        # 1c. Elementalism — resolve chosen mode
        if action_id.startswith("spell-elementalism-cast:"):
            _, uid, mode_id = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "elementalism" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Elementalism right now.")
            entry = next((m for m in ELEMENTALISM_MODES if m[0] == mode_id), None)
            if entry is None:
                raise ValueError("Choose a valid Elementalism effect.")
            self._utility_prompt = None
            self._elapse(1)
            if mode_id == "sculpt_element":
                sculpts = self.equipment_state.setdefault("elemental_sculpts", [])
                sculpts.append({
                    "caster_id": caster.id,
                    "caster_name": caster.name,
                    "location_id": self.location_id,
                    "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
                })
            self._note_learned(f"{caster.name} casts Elementalism ({entry[1].split(' — ')[0]}): {caster.name} {entry[2]}")
            return True

        # 2a. Minor Illusion — open sticky prompt
        if action_id.startswith("spell-minor-illusion:prompt:"):
            uid = action_id.removeprefix("spell-minor-illusion:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "minor_illusion" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Minor Illusion right now.")
            self._utility_prompt = {"kind": "minor_illusion", "caster_id": uid}
            return True

        # 2b. Minor Illusion — resolve Sound or Image (S/M non-Verbal, 1 min no Conc, replaces prior)
        if action_id.startswith("spell-minor-illusion-cast:"):
            _, uid, mode_id = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "minor_illusion" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Minor Illusion right now.")
            entry = next((m for m in MINOR_ILLUSION_MODES if m[0] == mode_id), None)
            if entry is None:
                raise ValueError("Choose Sound or Image for Minor Illusion.")
            self._utility_prompt = None
            self._elapse(1)
            dc = unit_spell_save_dc(caster, "minor_illusion")
            npcs = self._w4_living_npcs_here()
            fooled: list[str] = []
            discerned: list[str] = []
            for aid, aname in npcs:
                # Study action: Intelligence (Investigation) check vs Spell Save DC (SRD 5.2 p. 149).
                check = resolve_ability_check(self.dice, score=10, dc=dc)
                if check.success:
                    discerned.append(f"{aname} discerned it ({check.total} vs DC {dc})")
                else:
                    fooled.append(aname)
            fully_discerned = bool(npcs) and not fooled
            illusions = self.equipment_state.setdefault("minor_illusions", {})
            # SRD 5.2 p. 149: recasting Minor Illusion replaces your prior Minor Illusion.
            illusions[caster.id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "location_id": self.location_id,
                "mode": mode_id,
                "mode_label": entry[2],
                "dc": dc,
                "fully_discerned": fully_discerned,
                "expires_round": self.elapsed_rounds + ONE_MINUTE_ROUNDS,
            }
            benefit = (
                "Party gains Advantage on Stealth and Sleight of Hand checks here for 1 minute."
                if mode_id == "sound" and not fully_discerned
                else (
                    "Party gains Advantage on Stealth checks here for 1 minute."
                    if mode_id == "image" and not fully_discerned
                    else "Observers saw through the illusion; it appears faint to them."
                )
            )
            detail = f" ({'; '.join(discerned)})" if discerned else ""
            self._note_learned(
                f"{caster.name} silently weaves Minor Illusion ({entry[2]}, 1 min, no Concentration, "
                f"Study Investigation DC {dc}){detail}. {benefit}"
            )
            return True

        # 2c. Minor Illusion — dismiss
        if action_id.startswith("spell-minor-illusion:dismiss:"):
            uid = action_id.removeprefix("spell-minor-illusion:dismiss:")
            illusions = self.equipment_state.get("minor_illusions")
            if isinstance(illusions, dict):
                illusions.pop(uid, None)
            caster = units.get(uid)
            name = caster.name if caster is not None else uid
            self._note_learned(f"{name} dismisses Minor Illusion.")
            return True

        # 3a. Disguise Self — open sticky prompt
        if action_id.startswith("spell-disguise-self:prompt:"):
            uid = action_id.removeprefix("spell-disguise-self:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "disguise_self" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Disguise Self right now.")
            ok, reason, _ = self._w4_slot_status(caster, "disguise_self", 1)
            if not ok:
                raise ValueError(reason or "No level 1+ spell slot remaining.")
            self._utility_prompt = {"kind": "disguise_self", "caster_id": uid}
            return True

        # 3b. Disguise Self — resolve persona (L1 slot / free cast, 1 hr, no Conc)
        if action_id.startswith("spell-disguise-self-cast:"):
            _, uid, persona_id = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "disguise_self" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Disguise Self right now.")
            entry = next((p for p in DISGUISE_SELF_PERSONAS if p[0] == persona_id), None)
            if entry is None:
                raise ValueError("Choose a valid Disguise Self persona.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "disguise_self", 1)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 1
            self._elapse(1)
            dc = unit_spell_save_dc(caster, "disguise_self")
            _apply_illusion_status(
                caster,
                caster,
                "disguise_self",
                ["disguise_self"],
                rounds=ONE_HOUR_ROUNDS,
                concentration=False,
                slot=slot_rank,
                persona=entry[2],
                dc=dc,
            )
            disguises = self.equipment_state.setdefault("disguises", {})
            disguises[caster.id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "persona_id": persona_id,
                "persona_label": entry[2],
                "dc": dc,
                "cast_round": self.elapsed_rounds,
                "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            }
            self._note_learned(
                f"{caster.name} casts Disguise Self ({cost_note}, 1 hr, no Concentration) and appears as "
                f"{entry[2]} (Study Investigation DC {dc}; fails physical inspection). "
                f"{caster.name} gains Advantage on Deception and Performance checks."
            )
            return True

        # 3c. Disguise Self — dismiss
        if action_id.startswith("spell-disguise-self:dismiss:"):
            uid = action_id.removeprefix("spell-disguise-self:dismiss:")
            caster = units.get(uid)
            if caster is not None:
                remove_status(caster, spell="disguise_self", source=caster.id)
                sync_status(caster)
            disguises = self.equipment_state.get("disguises")
            if isinstance(disguises, dict):
                disguises.pop(uid, None)
            if hasattr(self, "_reaction_reset_on"):
                self._reaction_reset_on("disguise_ended")
            name = caster.name if caster is not None else uid
            self._note_learned(f"{name} drops Disguise Self and resumes their true appearance.")
            return True

        # 3d. Alter Self: Change Appearance — open sticky prompt
        if action_id.startswith("spell-alter-self:prompt:"):
            uid = action_id.removeprefix("spell-alter-self:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "alter_self" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Alter Self right now.")
            ok, reason, _ = self._w4_slot_status(caster, "alter_self", 2)
            if not ok:
                raise ValueError(reason or "No level 2+ spell slot remaining.")
            self._utility_prompt = {"kind": "alter_self", "caster_id": uid}
            return True

        # 3e. Alter Self: Change Appearance — resolve physical disguise (L2 slot, Conc 1 hr)
        if action_id.startswith("spell-alter-self-cast:"):
            _, uid, persona_id = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "alter_self" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Alter Self right now.")
            entry = next((p for p in DISGUISE_SELF_PERSONAS if p[0] == persona_id), None)
            if entry is None:
                raise ValueError("Choose a valid Alter Self appearance.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "alter_self", 2)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 2
            self._w4_end_concentration(caster)
            self._elapse(1)
            caster.concentrating_ability = "alter_self"
            caster.concentration_rounds_left = ONE_HOUR_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_illusion_status(
                caster,
                caster,
                "alter_self",
                ["alter_self"],
                rounds=ONE_HOUR_ROUNDS,
                concentration=True,
                slot=slot_rank,
                mode="appearance",
                appearance=entry[2],
                cast_round=self.elapsed_rounds,
            )
            alters = self.equipment_state.setdefault("alter_self_appearances", {})
            alters[caster.id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "persona_id": persona_id,
                "persona_label": entry[2],
                "cast_round": self.elapsed_rounds,
                "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            }
            self._note_learned(
                f"{caster.name} casts Alter Self: Change Appearance ({cost_note}, Concentration 1 hr) "
                f"and physically assumes the guise of {entry[2]}. "
                f"This physical transformation withstands illusion inspection and grants Advantage on Deception and Performance checks."
            )
            return True

        # 3f. Alter Self — dismiss
        if action_id.startswith("spell-alter-self:dismiss:"):
            uid = action_id.removeprefix("spell-alter-self:dismiss:")
            caster = units.get(uid)
            if caster is not None and caster.concentrating_ability == "alter_self":
                self._w4_end_concentration(caster)
            else:
                if caster is not None:
                    remove_status(caster, spell="alter_self", source=caster.id)
                    sync_status(caster)
                self._w4_clear_illusion_concentration_for(uid)
            name = caster.name if caster is not None else uid
            self._note_learned(f"{name} ends Concentration on Alter Self and returns to their natural form.")
            return True

        # 4a. Silent Image — open sticky prompt
        if action_id.startswith("spell-silent-image:prompt:"):
            uid = action_id.removeprefix("spell-silent-image:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "silent_image" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Silent Image right now.")
            ok, reason, _ = self._w4_slot_status(caster, "silent_image", 1)
            if not ok:
                raise ValueError(reason or "No level 1+ spell slot remaining.")
            self._utility_prompt = {"kind": "silent_image", "caster_id": uid}
            return True

        # 4b. Silent Image — resolve 15-ft Cube illusion (L1 slot / free cast, Conc 10 min)
        if action_id.startswith("spell-silent-image-cast:"):
            _, uid, form_id = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "silent_image" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Silent Image right now.")
            entry = next((f for f in SILENT_IMAGE_FORMS if f[0] == form_id), None)
            if entry is None:
                raise ValueError("Choose a valid Silent Image form.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "silent_image", 1)
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 1
            self._w4_end_concentration(caster)
            self._elapse(1)
            dc = unit_spell_save_dc(caster, "silent_image")
            caster.concentrating_ability = "silent_image"
            caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_illusion_status(
                caster,
                caster,
                "silent_image",
                ["silent_image"],
                rounds=TEN_MINUTES_ROUNDS,
                concentration=True,
                slot=slot_rank,
                form=entry[2],
                dc=dc,
            )
            npcs = self._w4_living_npcs_here()
            fooled: list[str] = []
            discerned: list[str] = []
            for aid, aname in npcs:
                check = resolve_ability_check(self.dice, score=10, dc=dc)
                if check.success:
                    discerned.append(f"{aname} discerned it ({check.total} vs DC {dc})")
                else:
                    fooled.append(aname)
            fully_discerned = bool(npcs) and not fooled
            images = self.equipment_state.setdefault("silent_images", {})
            images[caster.id] = {
                "caster_id": caster.id,
                "caster_name": caster.name,
                "location_id": self.location_id,
                "form_id": form_id,
                "form_label": entry[2],
                "dc": dc,
                "fully_discerned": fully_discerned,
                "expires_round": self.elapsed_rounds + TEN_MINUTES_ROUNDS,
            }
            benefit = (
                "Party gains Advantage on Stealth and Deception checks here while Concentration holds."
                if not fully_discerned
                else "Observers saw through the image and can see right through it."
            )
            detail = f" ({'; '.join(discerned)})" if discerned else ""
            self._note_learned(
                f"{caster.name} casts Silent Image ({cost_note}, 15-ft Cube, Concentration 10 min, "
                f"Study Investigation DC {dc}) projecting {entry[2]}{detail}. {benefit}"
            )
            return True

        # 4c. Silent Image — Move Silent Image (Magic action, no slot spend)
        if action_id.startswith("spell-silent-image:move:"):
            uid = action_id.removeprefix("spell-silent-image:move:")
            caster = units.get(uid)
            images = self.equipment_state.get("silent_images")
            row = images.get(uid) if isinstance(images, dict) else None
            if (
                not self._w4_caster_eligible(caster)
                or not isinstance(row, dict)
                or not is_silent_image_active(caster)
                or int(row.get("expires_round", 0)) <= self.elapsed_rounds
            ):
                raise ValueError("No active Silent Image to move.")
            self._elapse(1)
            row["location_id"] = self.location_id
            self._note_learned(
                f"{caster.name} uses a Magic action (no slot) to glide and animate Silent Image "
                f"({row.get('form_label', '15-ft visual phantom')}) into position in {self._location().name}."
            )
            return True

        # 4d. Silent Image — dismiss
        if action_id.startswith("spell-silent-image:dismiss:"):
            uid = action_id.removeprefix("spell-silent-image:dismiss:")
            caster = units.get(uid)
            if caster is not None and caster.concentrating_ability == "silent_image":
                self._w4_end_concentration(caster)
            else:
                self._w4_clear_illusion_concentration_for(uid)
            name = caster.name if caster is not None else uid
            self._note_learned(f"{name} ends Concentration on Silent Image; the phantom vanishes.")
            return True

        return False
