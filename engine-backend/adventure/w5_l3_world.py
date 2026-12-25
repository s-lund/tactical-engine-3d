"""Exploration & Ritual consumers for all 18 exploration-capable Level 3 SRD 5.2 spells.

Canonical rules: Spell Descriptions (Animate Dead p. 108, Clairvoyance p. 115,
Create Food and Water p. 120, Glyph of Warding pp. 136–137, Magic Circle pp. 145–146,
Major Image p. 147, Meld into Stone p. 148, Nondetection p. 151, Phantom Steed p. 152,
Plant Growth p. 153, Remove Curse p. 158, Sending p. 161, Speak with Dead p. 164,
Speak with Plants p. 164, Tiny Hut p. 169, Tongues pp. 169–170, Water Breathing p. 173,
Water Walk pp. 173–174), Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept
(p. 78), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

================================================================================
INTEGRATION HOOKS (4 lines for the integrator when wiring into W4SpellsWorld / WorldSession):
================================================================================
1. `engine-backend/adventure/w4_spells.py`:
   - Mix `W5L3SpellsWorld` into `W4SpellsWorld`.
   - In `_w4_utility_drawer_actions`: `rows.extend(self._w5_l3_drawer_actions())`
   - In `_w4_spell_action`: `if self._w5_l3_action(action_id): return`
   - In `_w4_detect_magic_scan`: `findings.extend(self._w5_l3_magic_auras_here())`
2. `engine-backend/adventure/w4_divination_world.py`:
   - In `_w4_prompt_view`: fall through to `self._w5_l3_prompt_view()` if earlier batches return None.
3. `engine-backend/adventure/world.py`:
   - In `_elapse(rounds)`: `self._w5_tick_l3_effects(rounds)`
   - On location travel: `self._w5_on_location_change(dest)`
================================================================================
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.abilities import unit_spell_save_dc
from srd.c5_l3_remaining import (
    ANIMATED_UNDEAD_KINDS,
    CLAIRVOYANCE_FOCUS_GP,
    CURSE_CONDITIONS,
    EIGHT_HOURS_ROUNDS,
    GLYPH_DAMAGE_TYPES,
    GLYPH_OF_WARDING_COST_GP,
    MAGIC_CIRCLE_COST_GP,
    MAGIC_CIRCLE_TYPES,
    MAJOR_IMAGE_FORMS,
    NONDETECTION_COST_GP,
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    RITUAL_EXTRA_ROUNDS,
    TEN_DAYS_ROUNDS,
    TEN_MINUTES_ROUNDS,
    TWENTY_FOUR_HOURS_ROUNDS,
    animated_reassert_count,
    animated_undead_count,
    available_l3_plus_ranks,
    can_cast_l3_ritual,
    has_active_curse,
    spend_l3_plus_slot,
)
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_l3_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 3,
    **extra,
) -> None:
    remove_status(target, spell=spell, source=caster.id)
    entry: dict = {
        "spell": spell,
        "source": caster.id,
        "side": caster.controller,
        "conditions": list(conditions),
        "rounds": rounds,
        "concentration": concentration,
        "slot": slot,
        **extra,
    }
    target.status_sources.append(entry)
    sync_status(target)


def _unit_has_l3_spell(unit, spell_id: str) -> bool:
    return spell_id in (getattr(unit, "granted_abilities", None) or [])


# Structured Sending message templates (all <= 25 words per SRD 5.2 p. 161).
_SENDING_TEMPLATES: tuple[tuple[str, str, str], ...] = (
    (
        "status",
        "Report Status & Request Intel",
        "We are holding steady. What danger lies ahead, and do you have word of the missing?",
    ),
    (
        "warning",
        "Warn of Incoming Danger",
        "Take shelter and bar the doors. Hostiles are moving nearby; stay hidden until we send word.",
    ),
    (
        "rally",
        "Request Aid / Rally",
        "We need supplies and safe passage at the next crossroads. Can you meet us at dusk?",
    ),
)

# Structured Speak with Dead questions (up to 5 questions per casting, SRD 5.2 p. 164).
_SPEAK_WITH_DEAD_QUESTIONS: tuple[tuple[str, str], ...] = (
    ("killer", "Who killed you and how did you fall?"),
    ("dangers", "What threats or traps lie beyond this room?"),
    ("secrets", "Where are the keys, valuables, or hidden passages kept?"),
    ("allies", "Who commanded you, and where can they be found?"),
    ("weakness", "What weakness did you know of in the creatures here?"),
)


class W5L3SpellsWorld:
    """Mixin on WorldSession providing exploration & ritual consumers for remaining L3 spells."""

    # ------------------------------------------------------------------
    # Slot-3..6 & Currency Helpers (work pre- and post-merge with c5-spine)
    # ------------------------------------------------------------------

    def _w5_slot_status(self: WorldSession, caster, min_level: int = 3) -> tuple[bool, str | None, str]:
        ranks = available_l3_plus_ranks(caster, min_level)
        if ranks:
            return True, None, f"L{ranks[0]} slot"
        return False, f"No Level {min_level}+ spell slots remaining.", f"L{min_level} slot"

    def _w5_spend_slot(self: WorldSession, caster, min_level: int = 3, requested_rank: int | None = None) -> tuple[int, str]:
        rank = spend_l3_plus_slot(caster, min_level=min_level, requested_rank=requested_rank)
        return rank, f"L{rank} slot"

    def _w5_gp_cost_info(self: WorldSession, gp: int) -> tuple[int, str]:
        if hasattr(self, "_w4_gp_cost_info"):
            return self._w4_gp_cost_info(gp)
        if hasattr(self, "_is_mill") and self._is_mill():
            return gp * 10, f"{gp * 10} sp ({gp} gp)"
        return gp, f"{gp} gp"

    def _w5_gp_afford(self: WorldSession, gp: int, mat_name: str, *, consumed: bool = True) -> tuple[bool, str | None, str]:
        cost, label = self._w5_gp_cost_info(gp)
        if self.currency >= cost:
            return True, None, label
        verb = "consumed by the spell" if consumed else "required as spellcasting focus (not consumed)"
        return False, f"Requires {mat_name} worth {label} ({verb}).", label

    def _w5_gp_spend(self: WorldSession, gp: int, mat_name: str) -> str:
        ok, reason, label = self._w5_gp_afford(gp, mat_name, consumed=True)
        if not ok:
            raise ValueError(reason or f"Not enough funds for {mat_name}.")
        cost, _ = self._w5_gp_cost_info(gp)
        self.currency -= cost
        return label

    def _w5_caster_eligible(self: WorldSession, caster) -> tuple[bool, str | None]:
        if hasattr(self, "_w4_caster_eligible"):
            ok = self._w4_caster_eligible(caster)
            if ok:
                return True, None
            from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
            return False, (
                UNTRAINED_ARMOR_CAST_REASON
                if caster is not None and unit_untrained_armor(caster)
                else "This hero cannot cast spells now."
            )
        if caster is None or caster.hp <= 0 or caster.dead:
            return False, "This hero cannot cast spells now."
        return True, None

    # ------------------------------------------------------------------
    # State Queries, O(1) Ticking, Travel Cleanup & Detect Magic Auras
    # ------------------------------------------------------------------

    def _w5_tiny_hut_active_here(self: WorldSession) -> dict | None:
        """Return active 8-hr Tiny Hut dome metadata if present in this location."""
        hut = self.equipment_state.get("tiny_hut")
        if not isinstance(hut, dict):
            return None
        if hut.get("location_id") != self.location_id:
            return None
        if int(hut.get("expires_round", 0)) <= self.elapsed_rounds:
            self._w5_clear_tiny_hut()
            return None
        return hut

    def _w5_clear_tiny_hut(self: WorldSession) -> None:
        self.equipment_state.pop("tiny_hut", None)

    def _w5_on_location_change(self: WorldSession, new_location_id: str) -> None:
        """Tiny Hut p. 169: ends early if caster leaves the stationary Emanation."""
        hut = self.equipment_state.get("tiny_hut")
        if isinstance(hut, dict) and hut.get("location_id") != new_location_id:
            self._w5_clear_tiny_hut()
            self._note_learned("Your Tiny Hut vanishes as you leave its stationary dome.")

    def _w5_has_water_breathing(self: WorldSession, unit) -> bool:
        return "water_breathing" in unit.conditions or any(
            e.get("spell") == "water_breathing" for e in unit.status_sources
        )

    def _w5_has_water_walk(self: WorldSession, unit) -> bool:
        return "water_walk" in unit.conditions or any(
            e.get("spell") == "water_walk" for e in unit.status_sources
        )

    def _w5_tongues_active_for(self: WorldSession, unit) -> bool:
        return "tongues" in unit.conditions or any(
            e.get("spell") == "tongues" for e in unit.status_sources
        )

    def _w5_nondetection_active_for(self: WorldSession, target_key: str) -> bool:
        nd = self.equipment_state.get("nondetection")
        if not isinstance(nd, dict):
            return False
        row = nd.get(target_key)
        if not isinstance(row, dict):
            return False
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            nd.pop(target_key, None)
            return False
        return True

    def _w5_clairvoyance_active_for(self: WorldSession, caster_id: str) -> dict | None:
        sensors = self.equipment_state.get("clairvoyance_sensors")
        if not isinstance(sensors, dict):
            return None
        row = sensors.get(caster_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            sensors.pop(caster_id, None)
            return None
        return row

    def _w5_phantom_steed_active_for(self: WorldSession, caster_id: str) -> dict | None:
        steeds = self.equipment_state.get("phantom_steeds")
        if not isinstance(steeds, dict):
            return None
        row = steeds.get(caster_id)
        if not isinstance(row, dict):
            return None
        if int(row.get("expires_round", 0)) <= self.elapsed_rounds:
            steeds.pop(caster_id, None)
            return None
        return row

    def _w5_tick_l3_effects(self: WorldSession, rounds: int) -> None:
        """O(1) expiry for all timed L3 exploration effects."""
        if rounds <= 0:
            return
        new_round = self.elapsed_rounds + rounds
        # 1) Tiny Hut (8 hr)
        hut = self.equipment_state.get("tiny_hut")
        if isinstance(hut, dict) and int(hut.get("expires_round", 0)) <= new_round:
            self._w5_clear_tiny_hut()
        # 2) Timed dict bags
        for bag_key in (
            "nondetection",
            "clairvoyance_sensors",
            "phantom_steeds",
            "major_images",
            "magic_circles",
            "animated_undead",
            "sending_blocked",
            "speak_with_dead_cooldowns",
        ):
            bag = self.equipment_state.get(bag_key)
            if isinstance(bag, dict):
                for k in [
                    key for key, row in bag.items()
                    if isinstance(row, dict)
                    and row.get("expires_round") is not None
                    and int(row.get("expires_round", 0)) <= new_round
                ]:
                    bag.pop(k, None)
        # 3) Conjured provisions food spoilage after 24 hours (water stays clean, SRD p. 120)
        prov = self.equipment_state.get("conjured_provisions")
        if isinstance(prov, dict) and prov.get("food_lb", 0) > 0:
            if int(prov.get("food_spoils_round", 0)) <= new_round:
                prov["food_lb"] = 0
                self._note_learned("The uneaten food from Create Food and Water spoils after 24 hours (the water remains clean).")
        # 4) O(1) decrement for long-duration L3 unit statuses
        long_spells = {"water_breathing", "water_walk", "tongues", "meld_into_stone", "nondetection", "speak_with_plants"}
        for unit in self._resource_units().values():
            changed = False
            kept = []
            for eff in unit.status_sources:
                if eff.get("spell") in long_spells:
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

    def _w5_l3_magic_auras_here(self: WorldSession) -> list[str]:
        """Detect Magic findings for active L3 exploration wards, domes, circles, illusions, and sensors."""
        findings: list[str] = []
        if self._w5_tiny_hut_active_here() is not None:
            findings.append("Area: Tiny Hut (Evocation) shelters this location.")
        circles = self.equipment_state.get("magic_circles")
        if isinstance(circles, dict):
            row = circles.get(self.location_id)
            if isinstance(row, dict) and int(row.get("expires_round", 0)) > self.elapsed_rounds:
                findings.append(
                    f"Ward: Magic Circle (Abjuration — vs {str(row.get('creature_type', '')).title()}) guards this floor."
                )
        glyphs = self.equipment_state.get("glyphs_of_warding")
        if isinstance(glyphs, dict):
            for g in glyphs.get(self.location_id, []) or []:
                if isinstance(g, dict):
                    findings.append(
                        f"Ward: Glyph of Warding (Abjuration — {g.get('summary', 'armed glyph')}) is inscribed here."
                    )
        images = self.equipment_state.get("major_images")
        if isinstance(images, dict):
            for row in images.values():
                if isinstance(row, dict) and row.get("location_id") == self.location_id:
                    exp = row.get("expires_round")
                    if exp is None or int(exp) > self.elapsed_rounds:
                        findings.append(f"Area: Major Image (Illusion — 20-ft Cube: {row.get('form_label', 'illusion')}).")
        sensors = self.equipment_state.get("clairvoyance_sensors")
        if isinstance(sensors, dict):
            for row in sensors.values():
                if (
                    isinstance(row, dict)
                    and row.get("target_location_id") == self.location_id
                    and int(row.get("expires_round", 0)) > self.elapsed_rounds
                ):
                    findings.append("Sensor: Clairvoyance (Divination — invisible luminous orb).")
        return findings

    # ------------------------------------------------------------------
    # Drawer Action Builder
    # ------------------------------------------------------------------

    def _w5_l3_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()

        for slot in self.party_slots:
            caster = units.get(slot.id)
            if caster is None:
                continue
            eligible, elig_reason = self._w5_caster_eligible(caster)
            slot_ok, slot_reason, cost_label = self._w5_slot_status(caster, 3)

            # 1. Remove Curse (p. 158)
            if _unit_has_l3_spell(caster, "remove_curse"):
                cursed = [u for u in units.values() if has_active_curse(u)]
                if cursed:
                    rows.append(WorldActionView(
                        id=f"spell-l3-remove-curse:open:{caster.id}",
                        label=f"Cast Remove Curse ({caster.name}, {cost_label})",
                        verb="utility_spell",
                        enabled=eligible and slot_ok,
                        reason=elig_reason or slot_reason,
                    ))
                else:
                    rows.append(WorldActionView(
                        id=f"spell-l3-remove-curse:none:{caster.id}",
                        label=f"Remove Curse ({caster.name})",
                        verb="utility_spell",
                        enabled=False,
                        reason="No party member or carried item is currently cursed.",
                    ))

            # 2. Water Breathing (p. 173, Action or Ritual)
            has_wb = _unit_has_l3_spell(caster, "water_breathing")
            has_wb_rit = can_cast_l3_ritual(caster, "water_breathing", slot.record)
            if has_wb or has_wb_rit:
                unbuffed = [u for u in units.values() if u.hp > 0 and not u.dead and not self._w5_has_water_breathing(u)]
                if not unbuffed:
                    rows.append(WorldActionView(
                        id=f"spell-l3-water-breathing:active:{caster.id}",
                        label=f"Water Breathing ({caster.name})",
                        verb="utility_spell",
                        enabled=False,
                        reason="The whole party can already breathe underwater.",
                    ))
                else:
                    if has_wb:
                        rows.append(WorldActionView(
                            id=f"spell-l3-water-breathing:slot:{caster.id}",
                            label=f"Cast Water Breathing ({caster.name}, {cost_label}, 24 hr)",
                            verb="utility_spell",
                            enabled=eligible and slot_ok,
                            reason=elig_reason or slot_reason,
                        ))
                    if has_wb_rit:
                        prefix = "Ritual" if has_wb else "Ritual Adept"
                        rows.append(WorldActionView(
                            id=f"spell-l3-water-breathing:ritual:{caster.id}",
                            label=f"{prefix}: Water Breathing ({caster.name}, 10 min, 24 hr, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        ))

            # 3. Water Walk (pp. 173–174, Action or Ritual)
            has_ww = _unit_has_l3_spell(caster, "water_walk")
            has_ww_rit = can_cast_l3_ritual(caster, "water_walk", slot.record)
            if has_ww or has_ww_rit:
                unbuffed = [u for u in units.values() if u.hp > 0 and not u.dead and not self._w5_has_water_walk(u)]
                if not unbuffed:
                    rows.append(WorldActionView(
                        id=f"spell-l3-water-walk:active:{caster.id}",
                        label=f"Water Walk ({caster.name})",
                        verb="utility_spell",
                        enabled=False,
                        reason="The whole party already has Water Walk.",
                    ))
                else:
                    if has_ww:
                        rows.append(WorldActionView(
                            id=f"spell-l3-water-walk:slot:{caster.id}",
                            label=f"Cast Water Walk ({caster.name}, {cost_label}, 1 hr)",
                            verb="utility_spell",
                            enabled=eligible and slot_ok,
                            reason=elig_reason or slot_reason,
                        ))
                    if has_ww_rit:
                        prefix = "Ritual" if has_ww else "Ritual Adept"
                        rows.append(WorldActionView(
                            id=f"spell-l3-water-walk:ritual:{caster.id}",
                            label=f"{prefix}: Water Walk ({caster.name}, 10 min, 1 hr, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        ))

            # 4. Tiny Hut (p. 169, 1 min or Ritual, 8 hr)
            has_hut = _unit_has_l3_spell(caster, "tiny_hut")
            has_hut_rit = can_cast_l3_ritual(caster, "tiny_hut", slot.record)
            hut_here = self._w5_tiny_hut_active_here()
            if has_hut or has_hut_rit:
                if hut_here is not None and hut_here.get("caster_id") == caster.id:
                    cur_light = hut_here.get("interior_light", "dim")
                    nxt = "darkness" if cur_light == "dim" else "dim"
                    rows.append(WorldActionView(
                        id=f"spell-l3-tiny-hut:light:{caster.id}:{nxt}",
                        label=f"Tiny Hut Interior: switch to {'Darkness' if nxt == 'darkness' else 'Dim Light'} ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    ))
                    rows.append(WorldActionView(
                        id=f"spell-l3-tiny-hut:dismiss:{caster.id}",
                        label=f"Dismiss Tiny Hut ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    ))
                else:
                    if has_hut:
                        rows.append(WorldActionView(
                            id=f"spell-l3-tiny-hut:slot:{caster.id}",
                            label=f"Cast Tiny Hut ({caster.name}, {cost_label}, 1 min, 8-hr shelter)",
                            verb="utility_spell",
                            enabled=eligible and slot_ok,
                            reason=elig_reason or slot_reason,
                        ))
                    if has_hut_rit:
                        prefix = "Ritual" if has_hut else "Ritual Adept"
                        rows.append(WorldActionView(
                            id=f"spell-l3-tiny-hut:ritual:{caster.id}",
                            label=f"{prefix}: Tiny Hut ({caster.name}, 11 min, 8-hr shelter, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        ))

            # 5. Speak with Dead (p. 164, Action, 10 ft, 10 min)
            if _unit_has_l3_spell(caster, "speak_with_dead"):
                rows.append(WorldActionView(
                    id=f"spell-l3-speak-dead:open:{caster.id}",
                    label=f"Cast Speak with Dead ({caster.name}, {cost_label}, 5 questions)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 6. Speak with Plants (p. 164, Action, Self, 10 min)
            if _unit_has_l3_spell(caster, "speak_with_plants"):
                rows.append(WorldActionView(
                    id=f"spell-l3-speak-plants:slot:{caster.id}",
                    label=f"Cast Speak with Plants ({caster.name}, {cost_label}, 30-ft Emanation)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 7. Sending (p. 161, Action, Unlimited)
            if _unit_has_l3_spell(caster, "sending"):
                rows.append(WorldActionView(
                    id=f"spell-l3-sending:open:{caster.id}",
                    label=f"Cast Sending ({caster.name}, {cost_label}, 25-word message)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 8. Tongues (pp. 169–170, Action, Touch, 1 hr)
            if _unit_has_l3_spell(caster, "tongues"):
                unbuffed = [u for u in units.values() if u.hp > 0 and not u.dead and not self._w5_tongues_active_for(u)]
                if not unbuffed:
                    rows.append(WorldActionView(
                        id=f"spell-l3-tongues:active:{caster.id}",
                        label=f"Tongues ({caster.name})",
                        verb="utility_spell",
                        enabled=False,
                        reason="All living party members already have Tongues active.",
                    ))
                else:
                    rows.append(WorldActionView(
                        id=f"spell-l3-tongues:open:{caster.id}",
                        label=f"Cast Tongues ({caster.name}, {cost_label}, 1 hr)",
                        verb="utility_spell",
                        enabled=eligible and slot_ok,
                        reason=elig_reason or slot_reason,
                    ))

            # 9. Clairvoyance (p. 115, 10 min, 1 mile, Conc 10 min, 100+ gp focus NOT consumed)
            if _unit_has_l3_spell(caster, "clairvoyance"):
                active_cv = self._w5_clairvoyance_active_for(caster.id)
                if active_cv is not None:
                    cur_sense = active_cv.get("sense", "seeing")
                    nxt_sense = "hearing" if cur_sense == "seeing" else "seeing"
                    rows.append(WorldActionView(
                        id=f"spell-l3-clairvoyance:switch:{caster.id}:{nxt_sense}",
                        label=f"Clairvoyance: switch sensor to {nxt_sense.title()} ({caster.name}, Bonus Action)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    ))
                else:
                    focus_ok, focus_reason, focus_label = self._w5_gp_afford(
                        CLAIRVOYANCE_FOCUS_GP, "a jeweled horn or glass eye focus", consumed=False
                    )
                    rows.append(WorldActionView(
                        id=f"spell-l3-clairvoyance:open:{caster.id}",
                        label=f"Cast Clairvoyance ({caster.name}, {cost_label}, 10 min, {focus_label} focus)",
                        verb="utility_spell",
                        enabled=eligible and slot_ok and focus_ok,
                        reason=elig_reason or focus_reason or slot_reason,
                    ))

            # 10. Major Image (p. 147, Action, 120 ft, Conc 10 min L3 / No Conc L4+)
            if _unit_has_l3_spell(caster, "major_image"):
                rows.append(WorldActionView(
                    id=f"spell-l3-major-image:open:{caster.id}",
                    label=f"Cast Major Image ({caster.name}, {cost_label}, 20-ft Cube)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 11. Meld into Stone (p. 148, Action or Ritual, 8 hr)
            has_meld = _unit_has_l3_spell(caster, "meld_into_stone")
            has_meld_rit = can_cast_l3_ritual(caster, "meld_into_stone", slot.record)
            if has_meld or has_meld_rit:
                if "melded_in_stone" in caster.conditions:
                    rows.append(WorldActionView(
                        id=f"spell-l3-meld-stone:exit:{caster.id}",
                        label=f"Exit Stone — end Meld into Stone ({caster.name})",
                        verb="utility_spell",
                        enabled=True,
                    ))
                else:
                    if has_meld:
                        rows.append(WorldActionView(
                            id=f"spell-l3-meld-stone:slot:{caster.id}",
                            label=f"Cast Meld into Stone ({caster.name}, {cost_label}, 8 hr)",
                            verb="utility_spell",
                            enabled=eligible and slot_ok,
                            reason=elig_reason or slot_reason,
                        ))
                    if has_meld_rit:
                        prefix = "Ritual" if has_meld else "Ritual Adept"
                        rows.append(WorldActionView(
                            id=f"spell-l3-meld-stone:ritual:{caster.id}",
                            label=f"{prefix}: Meld into Stone ({caster.name}, 10 min, 8 hr, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        ))

            # 12. Nondetection (p. 151, Action, Touch, 8 hr, 25+ gp diamond dust consumed)
            if _unit_has_l3_spell(caster, "nondetection"):
                gp_ok, gp_reason, gp_label = self._w5_gp_afford(
                    NONDETECTION_COST_GP, "diamond dust", consumed=True
                )
                rows.append(WorldActionView(
                    id=f"spell-l3-nondetection:open:{caster.id}",
                    label=f"Cast Nondetection ({caster.name}, {cost_label}, {gp_label}, 8 hr)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok and gp_ok,
                    reason=elig_reason or gp_reason or slot_reason,
                ))

            # 13. Phantom Steed (p. 152, 1 min or Ritual, 30 ft, 1 hr)
            has_ps = _unit_has_l3_spell(caster, "phantom_steed")
            has_ps_rit = can_cast_l3_ritual(caster, "phantom_steed", slot.record)
            if has_ps or has_ps_rit:
                if self._w5_phantom_steed_active_for(caster.id) is not None:
                    rows.append(WorldActionView(
                        id=f"spell-l3-phantom-steed:dismiss:{caster.id}",
                        label=f"Dismiss Phantom Steed ({caster.name}, 100 ft Speed)",
                        verb="utility_spell",
                        enabled=True,
                    ))
                else:
                    if has_ps:
                        rows.append(WorldActionView(
                            id=f"spell-l3-phantom-steed:slot:{caster.id}",
                            label=f"Cast Phantom Steed ({caster.name}, {cost_label}, 1 min, 100 ft Speed)",
                            verb="utility_spell",
                            enabled=eligible and slot_ok,
                            reason=elig_reason or slot_reason,
                        ))
                    if has_ps_rit:
                        prefix = "Ritual" if has_ps else "Ritual Adept"
                        rows.append(WorldActionView(
                            id=f"spell-l3-phantom-steed:ritual:{caster.id}",
                            label=f"{prefix}: Phantom Steed ({caster.name}, 11 min, 100 ft Speed, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        ))

            # 14. Create Food and Water (p. 120, Action, 30 ft, Inst)
            if _unit_has_l3_spell(caster, "create_food_and_water"):
                rows.append(WorldActionView(
                    id=f"spell-l3-food-water:slot:{caster.id}",
                    label=f"Cast Create Food and Water ({caster.name}, {cost_label}, 45 lb food + 30 gal water)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 15. Glyph of Warding (pp. 136–137, 1 hr, 200+ gp powdered diamond consumed)
            if _unit_has_l3_spell(caster, "glyph_of_warding"):
                gp_ok, gp_reason, gp_label = self._w5_gp_afford(
                    GLYPH_OF_WARDING_COST_GP, "powdered diamond", consumed=True
                )
                rows.append(WorldActionView(
                    id=f"spell-l3-glyph:open:{caster.id}",
                    label=f"Inscribe Glyph of Warding ({caster.name}, {cost_label}, 1 hr, {gp_label})",
                    verb="utility_spell",
                    enabled=eligible and slot_ok and gp_ok,
                    reason=elig_reason or gp_reason or slot_reason,
                ))

            # 16. Exploration Animate Dead (p. 108, 1 min, 24-hr control)
            if _unit_has_l3_spell(caster, "animate_dead"):
                rows.append(WorldActionView(
                    id=f"spell-l3-animate-dead:open:{caster.id}",
                    label=f"Cast Animate Dead ({caster.name}, {cost_label}, 1 min, 24-hr Undead)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

            # 17. Exploration Magic Circle (pp. 145–146, 1 min, 100+ gp salt & silver consumed)
            if _unit_has_l3_spell(caster, "magic_circle"):
                gp_ok, gp_reason, gp_label = self._w5_gp_afford(
                    MAGIC_CIRCLE_COST_GP, "salt and powdered silver", consumed=True
                )
                rows.append(WorldActionView(
                    id=f"spell-l3-magic-circle:open:{caster.id}",
                    label=f"Cast Magic Circle ({caster.name}, {cost_label}, 1 min, {gp_label})",
                    verb="utility_spell",
                    enabled=eligible and slot_ok and gp_ok,
                    reason=elig_reason or gp_reason or slot_reason,
                ))

            # 18. Exploration Plant Growth (p. 153, Action Overgrowth OR 8-hr Enrichment)
            if _unit_has_l3_spell(caster, "plant_growth"):
                rows.append(WorldActionView(
                    id=f"spell-l3-plant-growth:open:{caster.id}",
                    label=f"Cast Plant Growth ({caster.name}, {cost_label}, Overgrowth or 8-hr Enrichment)",
                    verb="utility_spell",
                    enabled=eligible and slot_ok,
                    reason=elig_reason or slot_reason,
                ))

        # Include sticky prompt options & zero-spend Cancel when a prompt is open
        prompt = self._w5_l3_prompt_view()
        if prompt is not None:
            rows.extend(prompt.options)
            rows.append(WorldActionView(
                id=prompt.cancel_action_id,
                label="Cancel",
                verb="utility_prompt",
                enabled=True,
            ))
        return rows

    # ------------------------------------------------------------------
    # Sticky WorldPromptView Builder (with zero-spend Cancel)
    # ------------------------------------------------------------------

    def _w5_l3_prompt_view(self: WorldSession) -> WorldPromptView | None:
        if self.mode != "explore" or self.dialogue_node:
            return None
        pending = self.equipment_state.get("l3_prompt")
        if not isinstance(pending, dict):
            return None
        kind = str(pending.get("kind") or "")
        uid = str(pending.get("caster_id") or "")
        units = self._resource_units()
        caster = units.get(uid)
        if caster is None:
            self.equipment_state.pop("l3_prompt", None)
            return None

        if kind == "remove_curse":
            options = [
                WorldActionView(
                    id=f"spell-l3-remove-curse:pick:{uid}:{u.id}",
                    label=f"Cleanse {u.name}",
                    verb="utility_prompt",
                    enabled=True,
                )
                for u in units.values()
                if has_active_curse(u)
            ]
            return WorldPromptView(
                id=f"l3_remove_curse:{uid}",
                title=f"Remove Curse — {caster.name}",
                description="Choose a cursed creature to cleanse (Level 3+ slot). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "speak_with_dead":
            corpses = self._w5_corpses_here()
            options = []
            cooldowns = self.equipment_state.get("speak_with_dead_cooldowns") or {}
            for cid, clabel, is_undead in corpses:
                cd_exp = int((cooldowns.get(cid) or {}).get("expires_round", 0))
                if is_undead:
                    options.append(WorldActionView(
                        id=f"spell-l3-speak-dead:pick:{uid}:{cid}",
                        label=f"{clabel} (Undead — ineligible)",
                        verb="utility_prompt",
                        enabled=False,
                        reason="Speak with Dead fails if the creature was Undead when it died.",
                    ))
                elif cd_exp > self.elapsed_rounds:
                    options.append(WorldActionView(
                        id=f"spell-l3-speak-dead:pick:{uid}:{cid}",
                        label=f"{clabel} (10-day cooldown)",
                        verb="utility_prompt",
                        enabled=False,
                        reason="This corpse was targeted by Speak with Dead within the past 10 days.",
                    ))
                else:
                    options.append(WorldActionView(
                        id=f"spell-l3-speak-dead:pick:{uid}:{cid}",
                        label=f"Question {clabel} (up to 5 questions)",
                        verb="utility_prompt",
                        enabled=True,
                    ))
            return WorldPromptView(
                id=f"l3_speak_with_dead:{uid}",
                title=f"Speak with Dead — {caster.name}",
                description="Choose a non-Undead corpse with a mouth within 10 ft (10-day cooldown). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "speak_with_dead_ask":
            cid = str(pending.get("corpse_id") or "")
            clabel = str(pending.get("corpse_label") or "Corpse")
            asked = set(pending.get("asked") or [])
            remaining = int(pending.get("remaining", 0))
            options = [
                WorldActionView(
                    id=f"spell-l3-speak-dead:ask:{uid}:{qid}",
                    label=qtext,
                    verb="utility_prompt",
                    enabled=qid not in asked and remaining > 0,
                    reason="Already asked." if qid in asked else None,
                )
                for qid, qtext in _SPEAK_WITH_DEAD_QUESTIONS
            ]
            return WorldPromptView(
                id=f"l3_speak_dead_ask:{uid}:{cid}",
                title=f"Speak with Dead ({clabel}) — {remaining} question{'s' if remaining != 1 else ''} left",
                description="Pose a question to the corpse's animating spirit (brief, cryptic answers from life).",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "sending":
            contacts = self._w5_sending_contacts()
            options = []
            for contact_id, contact_label, cross_planar in contacts:
                for tmpl_id, tmpl_title, _ in _SENDING_TEMPLATES:
                    tag = " [Other Plane · 5% fail]" if cross_planar else ""
                    options.append(WorldActionView(
                        id=f"spell-l3-sending:send:{uid}:{contact_id}:{tmpl_id}",
                        label=f"To {contact_label}{tag}: {tmpl_title}",
                        verb="utility_prompt",
                        enabled=True,
                    ))
            return WorldPromptView(
                id=f"l3_sending:{uid}",
                title=f"Sending — {caster.name}",
                description="Send a 25-word telepathic message and receive an immediate reply. Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "tongues":
            options = [
                WorldActionView(
                    id=f"spell-l3-tongues:pick:{uid}:{u.id}",
                    label=f"Touch {u.name} (1 hr universal speech & comprehension)",
                    verb="utility_prompt",
                    enabled=True,
                )
                for u in units.values()
                if u.hp > 0 and not u.dead and not self._w5_tongues_active_for(u)
            ]
            return WorldPromptView(
                id=f"l3_tongues:{uid}",
                title=f"Tongues — {caster.name}",
                description="Choose a willing creature to touch (1 hr, Level 3+ slot). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "clairvoyance":
            locs = self._w5_clairvoyance_locations()
            options = []
            for loc_id, loc_label in locs:
                for sense in ("seeing", "hearing"):
                    options.append(WorldActionView(
                        id=f"spell-l3-clairvoyance:pick:{uid}:{loc_id}:{sense}",
                        label=f"{loc_label} — {sense.title()} sensor",
                        verb="utility_prompt",
                        enabled=True,
                    ))
            return WorldPromptView(
                id=f"l3_clairvoyance:{uid}",
                title=f"Clairvoyance — {caster.name}",
                description="Choose a familiar or nearby location and sense (10 min cast, Conc 10 min, 100 gp focus not consumed). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "major_image":
            ranks = available_l3_plus_ranks(caster, 3)
            options = []
            for fid, flabel in MAJOR_IMAGE_FORMS:
                for r in ranks[:2]:  # Show lowest L3 and first L4+ if available
                    note = "until dispelled, no Conc" if r >= 4 else "Conc 10 min"
                    options.append(WorldActionView(
                        id=f"spell-l3-major-image:pick:{uid}:{fid}:{r}",
                        label=f"{flabel} (L{r} slot · {note})",
                        verb="utility_prompt",
                        enabled=True,
                    ))
            return WorldPromptView(
                id=f"l3_major_image:{uid}",
                title=f"Major Image — {caster.name}",
                description="Choose a 20-ft Cube multisensory illusion (L4+ lasts until dispelled without Concentration). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "nondetection":
            options = [
                WorldActionView(
                    id=f"spell-l3-nondetection:pick:{uid}:unit:{u.id}",
                    label=f"Shield {u.name} (8 hr, 25 gp diamond dust)",
                    verb="utility_prompt",
                    enabled=not self._w5_nondetection_active_for(f"unit:{u.id}"),
                    reason="Already protected by Nondetection." if self._w5_nondetection_active_for(f"unit:{u.id}") else None,
                )
                for u in units.values()
                if u.hp > 0 and not u.dead
            ]
            options.append(WorldActionView(
                id=f"spell-l3-nondetection:pick:{uid}:location:{self.location_id}",
                label=f"Shield this room/camp ({self._location().name}, 8 hr, 25 gp)",
                verb="utility_prompt",
                enabled=not self._w5_nondetection_active_for(f"location:{self.location_id}"),
                reason="Location already shielded." if self._w5_nondetection_active_for(f"location:{self.location_id}") else None,
            ))
            return WorldPromptView(
                id=f"l3_nondetection:{uid}",
                title=f"Nondetection — {caster.name}",
                description="Hide a creature or 10-ft place/object from Divination & scrying for 8 hr (consumes 25 gp). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "glyph_of_warding":
            ranks = available_l3_plus_ranks(caster, 3)
            slot_rank = ranks[0] if ranks else 3
            dice_n = 5 + max(0, slot_rank - 3)
            options = [
                WorldActionView(
                    id=f"spell-l3-glyph:explosive:{uid}:{dtype}:{slot_rank}",
                    label=f"Explosive Rune — {dice_n}d8 {dtype.title()} (20-ft Sphere, L{slot_rank} slot)",
                    verb="utility_prompt",
                    enabled=True,
                )
                for dtype in GLYPH_DAMAGE_TYPES
            ]
            options.append(WorldActionView(
                id=f"spell-l3-glyph:spell:{uid}:bestow_curse:{slot_rank}",
                label=f"Spell Glyph — store Bestow Curse (level <= {slot_rank})",
                verb="utility_prompt",
                enabled=True,
            ))
            return WorldPromptView(
                id=f"l3_glyph:{uid}",
                title=f"Glyph of Warding — {caster.name}",
                description="Inscribe an Explosive Rune or Spell Glyph (1 hr, consumes 200 gp powdered diamond). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "animate_dead":
            ranks = available_l3_plus_ranks(caster, 3)
            slot_rank = ranks[0] if ranks else 3
            cnt = animated_undead_count(slot_rank)
            options = [
                WorldActionView(
                    id=f"spell-l3-animate-dead:pick:{uid}:{k}:{slot_rank}",
                    label=f"Raise {cnt} {k.title()}{'s' if cnt != 1 else ''} (L{slot_rank} slot, 24 hr)",
                    verb="utility_prompt",
                    enabled=True,
                )
                for k, _ in ANIMATED_UNDEAD_KINDS
            ]
            existing = (self.equipment_state.get("animated_undead") or {}).get(uid)
            if isinstance(existing, dict) and existing.get("count", 0) > 0:
                cap = animated_reassert_count(slot_rank)
                options.append(WorldActionView(
                    id=f"spell-l3-animate-dead:reassert:{uid}:{slot_rank}",
                    label=f"Reassert control over up to {cap} existing Undead (L{slot_rank} slot)",
                    verb="utility_prompt",
                    enabled=True,
                ))
            return WorldPromptView(
                id=f"l3_animate_dead:{uid}",
                title=f"Animate Dead — {caster.name}",
                description="Raise Skeleton(s) or Zombie(s) under your control for 24 hours (1 min cast). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "magic_circle":
            ranks = available_l3_plus_ranks(caster, 3)
            slot_rank = ranks[0] if ranks else 3
            hrs = 1 + max(0, slot_rank - 3)
            options = []
            for ctype in MAGIC_CIRCLE_TYPES:
                options.append(WorldActionView(
                    id=f"spell-l3-magic-circle:pick:{uid}:{ctype}:normal:{slot_rank}",
                    label=f"Ward Out {ctype.title()} ({hrs} hr, L{slot_rank} slot, 100 gp)",
                    verb="utility_prompt",
                    enabled=True,
                ))
                options.append(WorldActionView(
                    id=f"spell-l3-magic-circle:pick:{uid}:{ctype}:reverse:{slot_rank}",
                    label=f"Reverse / Trap In {ctype.title()} ({hrs} hr, L{slot_rank} slot, 100 gp)",
                    verb="utility_prompt",
                    enabled=True,
                ))
            return WorldPromptView(
                id=f"l3_magic_circle:{uid}",
                title=f"Magic Circle — {caster.name}",
                description="Choose creature type and ward direction (1 min, consumes 100 gp salt & silver). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        if kind == "plant_growth":
            enriched = self.equipment_state.get("enriched_locations") or {}
            already_enriched = self.location_id in enriched
            options = [
                WorldActionView(
                    id=f"spell-l3-plant-growth:pick:{uid}:overgrowth",
                    label="Overgrowth (Action — 100-ft Sphere of 4× movement thickets)",
                    verb="utility_prompt",
                    enabled=True,
                ),
                WorldActionView(
                    id=f"spell-l3-plant-growth:pick:{uid}:enrichment",
                    label="Enrichment (8 hours — double food yield in 1/2-mile radius for 365 days)",
                    verb="utility_prompt",
                    enabled=not already_enriched,
                    reason="Plants here already benefited from Plant Growth this year." if already_enriched else None,
                ),
            ]
            return WorldPromptView(
                id=f"l3_plant_growth:{uid}",
                title=f"Plant Growth — {caster.name}",
                description="Choose Overgrowth (Action) or Enrichment (8 hours). Cancel spends nothing.",
                options=options,
                cancel_action_id="spell-l3-prompt:cancel",
            )

        return None

    # ------------------------------------------------------------------
    # Discovery Helpers for Corpses, Contacts & Clairvoyance Locations
    # ------------------------------------------------------------------

    def _w5_corpses_here(self: WorldSession) -> list[tuple[str, str, bool]]:
        """Return [(corpse_id, label, was_undead)] available in the current location."""
        loc = self._location()
        out: list[tuple[str, str, bool]] = []
        enc = self.ir.encounter_at(loc.id)
        if enc is not None and enc.id in self.cleared_encounters:
            low = (enc.id + " " + getattr(enc, "name", "")).lower()
            is_undead = any(k in low for k in ("skeleton", "zombie", "ghoul", "specter", "wraith", "wight", "kessel", "vale"))
            out.append((f"corpse:{enc.id}", f"Fallen remains ({enc.id})", is_undead))
        # Always allow any authored corpse registered in equipment_state["corpses_here"]
        extra = (self.equipment_state.get("corpses_here") or {}).get(loc.id, [])
        for row in extra:
            if isinstance(row, dict):
                out.append((str(row["id"]), str(row["label"]), bool(row.get("was_undead", False))))
        if not out:
            out.append((f"corpse:fallen_traveler:{loc.id}", "Fallen Wayfarer's Remains", False))
        return out

    def _w5_sending_contacts(self: WorldSession) -> list[tuple[str, str, bool]]:
        """Return [(contact_id, label, cross_planar)] of familiar NPCs / allies."""
        contacts: list[tuple[str, str, bool]] = []
        for npc in getattr(self.ir, "npcs", []) or []:
            contacts.append((npc.id, getattr(npc, "name", npc.id), False))
        extra = self.equipment_state.get("sending_contacts") or []
        for row in extra:
            if isinstance(row, dict):
                contacts.append((str(row["id"]), str(row["label"]), bool(row.get("cross_planar", False))))
        if not contacts:
            contacts.append(("contact.quartermaster", "Keep Quartermaster", False))
        return contacts[:6]

    def _w5_clairvoyance_locations(self: WorldSession) -> list[tuple[str, str]]:
        """Familiar (visited) or obvious nearby (adjacent exit) locations within 1 mile."""
        loc = self._location()
        seen: set[str] = set()
        out: list[tuple[str, str]] = []
        for ex in loc.exits:
            if ex.to not in seen:
                seen.add(ex.to)
                try:
                    dest = self.ir.location(ex.to)
                    out.append((ex.to, f"Nearby: {dest.name}"))
                except Exception:
                    out.append((ex.to, f"Nearby: {ex.to}"))
        for vid in sorted(getattr(self, "visited", set()) or ()):
            if vid != loc.id and vid not in seen:
                seen.add(vid)
                try:
                    dest = self.ir.location(vid)
                    out.append((vid, f"Familiar: {dest.name}"))
                except Exception:
                    out.append((vid, f"Familiar: {vid}"))
        if not out:
            out.append((loc.id, f"Current: {loc.name}"))
        return out

    # ------------------------------------------------------------------
    # Action Handler
    # ------------------------------------------------------------------

    def _w5_l3_action(self: WorldSession, action_id: str) -> bool:
        """Handle any `spell-l3-*` exploration action. Returns True if handled."""
        if action_id == "spell-l3-prompt:cancel":
            self.equipment_state.pop("l3_prompt", None)
            self._note_learned("Canceled without spending a spell slot or materials.")
            return True

        if not action_id.startswith("spell-l3-"):
            return False

        units = self._resource_units()
        parts = action_id.split(":")
        prefix = parts[0]

        # ---- 1. Remove Curse ----
        if prefix == "spell-l3-remove-curse":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "remove_curse"):
                raise ValueError(reason or "That hero cannot cast Remove Curse right now.")
            if op == "open":
                if not any(has_active_curse(u) for u in units.values()):
                    raise ValueError("No party member or carried item is currently cursed.")
                self.equipment_state["l3_prompt"] = {"kind": "remove_curse", "caster_id": uid}
                return True
            if op == "pick":
                tid = parts[3]
                target = units.get(tid)
                if target is None or not has_active_curse(target):
                    raise ValueError("That creature is not affected by a curse.")
                _, cost_label = self._w5_spend_slot(caster, 3)
                for cond in sorted(CURSE_CONDITIONS):
                    target.conditions = [c for c in target.conditions if c != cond]
                remove_status(target, spell="bestow_curse")
                target.spell_modifiers.pop("bestow_curse", None)
                target.spell_modifiers.pop("cursed_attunement", None)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                self._note_learned(f"{caster.name} casts Remove Curse ({cost_label}) on {target.name}, ending all curses and cursed Attunement.")
                return True

        # ---- 2. Water Breathing ----
        if prefix == "spell-l3-water-breathing":
            mode, uid = parts[1], parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok:
                raise ValueError(reason or "That hero cannot cast Water Breathing.")
            targets = [u for u in units.values() if u.hp > 0 and not u.dead and not self._w5_has_water_breathing(u)][:10]
            if not targets:
                raise ValueError("The whole party can already breathe underwater.")
            if mode == "ritual":
                if not can_cast_l3_ritual(caster, "water_breathing", slot.record if slot else None):
                    raise ValueError("That hero cannot cast Water Breathing as a Ritual.")
                cost_desc = "10-min Ritual (no slot)"
                elapsed = RITUAL_EXTRA_ROUNDS + 1
                rank = 3
            elif mode == "slot":
                if not _unit_has_l3_spell(caster, "water_breathing"):
                    raise ValueError("Water Breathing is not prepared.")
                rank, cost_desc = self._w5_spend_slot(caster, 3)
                elapsed = 1
            else:
                raise ValueError("The whole party can already breathe underwater.")
            for u in targets:
                _apply_l3_status(caster, u, "water_breathing", ["water_breathing"], rounds=TWENTY_FOUR_HOURS_ROUNDS, slot=rank)
            self._elapse(elapsed)
            names = ", ".join(u.name for u in targets)
            self._note_learned(f"{caster.name} casts Water Breathing ({cost_desc}): {names} can breathe underwater for 24 hours.")
            return True

        # ---- 3. Water Walk ----
        if prefix == "spell-l3-water-walk":
            mode, uid = parts[1], parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok:
                raise ValueError(reason or "That hero cannot cast Water Walk.")
            targets = [u for u in units.values() if u.hp > 0 and not u.dead and not self._w5_has_water_walk(u)][:10]
            if not targets:
                raise ValueError("The whole party already has Water Walk.")
            if mode == "ritual":
                if not can_cast_l3_ritual(caster, "water_walk", slot.record if slot else None):
                    raise ValueError("That hero cannot cast Water Walk as a Ritual.")
                cost_desc = "10-min Ritual (no slot)"
                elapsed = RITUAL_EXTRA_ROUNDS + 1
                rank = 3
            elif mode == "slot":
                if not _unit_has_l3_spell(caster, "water_walk"):
                    raise ValueError("Water Walk is not prepared.")
                rank, cost_desc = self._w5_spend_slot(caster, 3)
                elapsed = 1
            else:
                raise ValueError("The whole party already has Water Walk.")
            for u in targets:
                _apply_l3_status(caster, u, "water_walk", ["water_walk"], rounds=ONE_HOUR_ROUNDS, slot=rank)
            self._elapse(elapsed)
            names = ", ".join(u.name for u in targets)
            self._note_learned(f"{caster.name} casts Water Walk ({cost_desc}): {names} can stride across liquids as solid ground for 1 hour.")
            return True

        # ---- 4. Tiny Hut ----
        if prefix == "spell-l3-tiny-hut":
            mode, uid = parts[1], parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if mode == "dismiss":
                self._w5_clear_tiny_hut()
                self._note_learned(f"{caster.name if caster else 'The caster'} dismisses Tiny Hut.")
                return True
            if mode == "light":
                hut = self._w5_tiny_hut_active_here()
                if hut is None:
                    raise ValueError("No active Tiny Hut here.")
                nxt = parts[3] if len(parts) > 3 else "darkness"
                hut["interior_light"] = "darkness" if nxt == "darkness" else "dim"
                self._note_learned(f"Tiny Hut interior shifts to {'Darkness' if hut['interior_light'] == 'darkness' else 'Dim Light'}.")
                return True
            ok, reason = self._w5_caster_eligible(caster)
            if not ok:
                raise ValueError(reason or "That hero cannot cast Tiny Hut.")
            if mode == "ritual":
                if not can_cast_l3_ritual(caster, "tiny_hut", slot.record if slot else None):
                    raise ValueError("That hero cannot cast Tiny Hut as a Ritual.")
                cost_desc = "11-min Ritual (no slot)"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            elif mode == "slot":
                if not _unit_has_l3_spell(caster, "tiny_hut"):
                    raise ValueError("Tiny Hut is not prepared.")
                _, cost_desc = self._w5_spend_slot(caster, 3)
                elapsed = ONE_MINUTE_ROUNDS
            else:
                raise ValueError("Invalid Tiny Hut action.")
            self._elapse(elapsed)
            self.equipment_state["tiny_hut"] = {
                "caster_id": uid,
                "location_id": self.location_id,
                "interior_light": "dim",
                "expires_round": self.elapsed_rounds + EIGHT_HOURS_ROUNDS,
            }
            self._note_learned(
                f"{caster.name} erects a stationary 10-ft Tiny Hut ({cost_desc}) for 8 hours — "
                "outsiders and spells of level 3 or lower cannot pass through."
            )
            return True

        # ---- 5. Speak with Dead ----
        if prefix == "spell-l3-speak-dead":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "speak_with_dead"):
                raise ValueError(reason or "That hero cannot cast Speak with Dead.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "speak_with_dead", "caster_id": uid}
                return True
            if op == "pick":
                cid = ":".join(parts[3:])
                corpse = next((c for c in self._w5_corpses_here() if c[0] == cid), None)
                if corpse is None:
                    raise ValueError("That corpse is not here.")
                if corpse[2]:
                    raise ValueError("Speak with Dead fails if the creature was Undead when it died.")
                cooldowns = self.equipment_state.setdefault("speak_with_dead_cooldowns", {})
                if int((cooldowns.get(cid) or {}).get("expires_round", 0)) > self.elapsed_rounds:
                    raise ValueError("This corpse was targeted by Speak with Dead within the past 10 days.")
                _, cost_label = self._w5_spend_slot(caster, 3)
                self._elapse(1)
                cooldowns[cid] = {"expires_round": self.elapsed_rounds + TEN_DAYS_ROUNDS}
                self.equipment_state["l3_prompt"] = {
                    "kind": "speak_with_dead_ask",
                    "caster_id": uid,
                    "corpse_id": cid,
                    "corpse_label": corpse[1],
                    "remaining": 5,
                    "asked": [],
                }
                self._note_learned(f"{caster.name} casts Speak with Dead ({cost_label}) on {corpse[1]} — you may pose up to 5 questions.")
                return True
            if op == "ask":
                qid = parts[3]
                pending = self.equipment_state.get("l3_prompt")
                if not isinstance(pending, dict) or pending.get("kind") != "speak_with_dead_ask":
                    raise ValueError("No active Speak with Dead session.")
                rem = int(pending.get("remaining", 0))
                if rem <= 0:
                    self.equipment_state.pop("l3_prompt", None)
                    raise ValueError("All 5 questions have been answered.")
                asked = list(pending.get("asked") or [])
                if qid in asked:
                    raise ValueError("You already asked that question.")
                answers = {
                    "killer": "Cold iron and ambush in the dark... before I could draw steel.",
                    "dangers": "Watch the shadowed thresholds ahead — guards and snare-wire wait beyond.",
                    "secrets": "Look behind the loose masonry near the iron chest; nothing stays unguarded long.",
                    "allies": "We answered to the captain deeper inside... I knew no more before the end.",
                    "weakness": "Fire and bright light drove the worst of them back into the damp.",
                }
                asked.append(qid)
                rem -= 1
                pending["asked"] = asked
                pending["remaining"] = rem
                self._note_learned(f"{pending.get('corpse_label', 'The corpse')} rasps: \"{answers.get(qid, 'Only silence answers.')}\" ({rem} question{'s' if rem != 1 else ''} left).")
                if rem <= 0:
                    self.equipment_state.pop("l3_prompt", None)
                return True

        # ---- 6. Speak with Plants ----
        if prefix == "spell-l3-speak-plants":
            uid = parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "speak_with_plants"):
                raise ValueError(reason or "That hero cannot cast Speak with Plants.")
            rank, cost_label = self._w5_spend_slot(caster, 3)
            _apply_l3_status(caster, caster, "speak_with_plants", ["speak_with_plants"], rounds=TEN_MINUTES_ROUNDS, slot=rank)
            self.equipment_state.setdefault("cleared_plant_terrain", {})[self.location_id] = True
            self._elapse(1)
            self._note_learned(
                f"{caster.name} casts Speak with Plants ({cost_label}, 10 min): nearby roots and moss whisper "
                "of booted trespassers passing within the past day, and tangled undergrowth parts into clear footing."
            )
            return True

        # ---- 7. Sending ----
        if prefix == "spell-l3-sending":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "sending"):
                raise ValueError(reason or "That hero cannot cast Sending.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "sending", "caster_id": uid}
                return True
            if op == "send":
                contact_id, tmpl_id = parts[3], parts[4]
                contact = next((c for c in self._w5_sending_contacts() if c[0] == contact_id), None)
                tmpl = next((t for t in _SENDING_TEMPLATES if t[0] == tmpl_id), None)
                if contact is None or tmpl is None:
                    raise ValueError("Invalid Sending recipient or message.")
                blocked = self.equipment_state.get("sending_blocked") or {}
                blk_row = blocked.get(contact_id)
                if isinstance(blk_row, dict) and int(blk_row.get("expires_round", 0)) > self.elapsed_rounds:
                    _, cost_label = self._w5_spend_slot(caster, 3)
                    self.equipment_state.pop("l3_prompt", None)
                    self._elapse(1)
                    self._note_learned(f"{caster.name} casts Sending ({cost_label}) to {contact[1]}, but learns the recipient has blocked Sending for 8 hours.")
                    return True
                _, cost_label = self._w5_spend_slot(caster, 3)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                # SRD 5.2 p. 161: 5% failure chance across planes (roll 1 on d20).
                if contact[2] and self.rng.randint(1, 20) == 1:
                    self._note_learned(f"{caster.name} casts Sending ({cost_label}) across planes to {contact[1]}, but the planar transmission fails.")
                    return True
                self._note_learned(
                    f"{caster.name} casts Sending ({cost_label}) to {contact[1]}: \"{tmpl[2]}\" — "
                    f"{contact[1]} replies at once: \"Message received. Stay sharp; we hold our post until you return.\""
                )
                return True

        # ---- 8. Tongues ----
        if prefix == "spell-l3-tongues":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "tongues"):
                raise ValueError(reason or "That hero cannot cast Tongues.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "tongues", "caster_id": uid}
                return True
            if op == "pick":
                tid = parts[3]
                target = units.get(tid)
                if target is None or target.hp <= 0 or target.dead:
                    raise ValueError("Choose a living willing creature.")
                if self._w5_tongues_active_for(target):
                    raise ValueError(f"{target.name} already has Tongues active.")
                rank, cost_label = self._w5_spend_slot(caster, 3)
                _apply_l3_status(caster, target, "tongues", ["tongues"], rounds=ONE_HOUR_ROUNDS, slot=rank)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                self._note_learned(f"{caster.name} casts Tongues ({cost_label}) on {target.name} (1 hr: speaks, signs, and understands any language).")
                return True

        # ---- 9. Clairvoyance ----
        if prefix == "spell-l3-clairvoyance":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "clairvoyance"):
                raise ValueError(reason or "That hero cannot cast Clairvoyance.")
            if op == "switch":
                sensor = self._w5_clairvoyance_active_for(uid)
                if sensor is None:
                    raise ValueError("No active Clairvoyance sensor.")
                nxt = "hearing" if parts[3] == "hearing" else "seeing"
                sensor["sense"] = nxt
                self._note_learned(f"{caster.name} switches their Clairvoyance sensor at {sensor.get('target_label', 'target')} to {nxt.title()} (Bonus Action).")
                return True
            if op == "open":
                focus_ok, focus_reason, _ = self._w5_gp_afford(
                    CLAIRVOYANCE_FOCUS_GP, "a jeweled horn or glass eye focus", consumed=False
                )
                if not focus_ok:
                    raise ValueError(focus_reason or "Requires 100 gp spellcasting focus.")
                self.equipment_state["l3_prompt"] = {"kind": "clairvoyance", "caster_id": uid}
                return True
            if op == "pick":
                loc_id, sense = parts[3], parts[4]
                focus_ok, focus_reason, _ = self._w5_gp_afford(
                    CLAIRVOYANCE_FOCUS_GP, "a jeweled horn or glass eye focus", consumed=False
                )
                if not focus_ok:
                    raise ValueError(focus_reason or "Requires 100 gp spellcasting focus.")
                _, cost_label = self._w5_spend_slot(caster, 3)
                if hasattr(self, "_w4_end_concentration"):
                    self._w4_end_concentration(caster)
                caster.concentrating_ability = "clairvoyance"
                caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
                caster.concentration_target_ids = [caster.id]
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(TEN_MINUTES_ROUNDS)
                # Nondetection check on target location (SRD p. 151)!
                if self._w5_nondetection_active_for(f"location:{loc_id}"):
                    self._note_learned(f"{caster.name} casts Clairvoyance ({cost_label}, 10 min), but Nondetection shields that location from scrying.")
                    return True
                # Private Sanctum check on target/origin location (SRD p. 156)!
                from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

                crosses = loc_id != self.location_id
                sense_query = "vision" if sense == "sight" else "sound"
                if (
                    sanctum_blocks(self, "divination_sensor", location_id=loc_id, crosses_boundary=crosses, target_inside=True)
                    or (crosses and sanctum_blocks(self, "divination_sensor", location_id=self.location_id, crosses_boundary=True, target_inside=True))
                    or (crosses and sanctum_blocks(self, sense_query, location_id=loc_id, crosses_boundary=True, target_inside=True))
                ):
                    self._note_learned(
                        f"{caster.name} casts Clairvoyance ({cost_label}, 10 min), but Private Sanctum blocks the sensor."
                    )
                    return True
                try:
                    tloc = self.ir.location(loc_id)
                    tlabel = tloc.name
                except Exception:
                    tlabel = loc_id
                enc = self.ir.encounter_at(loc_id)
                enc_note = (
                    f" Hostile movement detected ({enc.id})."
                    if enc is not None and enc.id not in self.cleared_encounters
                    else " No active hostiles detected there."
                )
                self.equipment_state.setdefault("clairvoyance_sensors", {})[uid] = {
                    "caster_id": uid,
                    "target_location_id": loc_id,
                    "target_label": tlabel,
                    "sense": sense,
                    "expires_round": self.elapsed_rounds + TEN_MINUTES_ROUNDS,
                }
                self._note_learned(
                    f"{caster.name} casts Clairvoyance ({cost_label}, 10 min, focus retained — {sense.title()} sensor) on {tlabel}.{enc_note}"
                )
                return True

        # ---- 10. Major Image ----
        if prefix == "spell-l3-major-image":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "major_image"):
                raise ValueError(reason or "That hero cannot cast Major Image.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "major_image", "caster_id": uid}
                return True
            if op == "pick":
                fid, req_rank = parts[3], int(parts[4])
                flabel = dict(MAJOR_IMAGE_FORMS).get(fid, fid)
                rank, cost_label = self._w5_spend_slot(caster, 3, requested_rank=req_rank)
                permanent = rank >= 4
                if not permanent:
                    if hasattr(self, "_w4_end_concentration"):
                        self._w4_end_concentration(caster)
                    caster.concentrating_ability = "major_image"
                    caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
                    caster.concentration_target_ids = [caster.id]
                dc = unit_spell_save_dc(caster, "major_image")
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                self.equipment_state.setdefault("major_images", {})[uid] = {
                    "caster_id": uid,
                    "location_id": self.location_id,
                    "form": fid,
                    "form_label": flabel,
                    "dc": dc,
                    "permanent_no_conc": permanent,
                    "expires_round": None if permanent else self.elapsed_rounds + TEN_MINUTES_ROUNDS,
                }
                dur_note = "until dispelled, no Concentration" if permanent else "Concentration, 10 min"
                self._note_learned(f"{caster.name} casts Major Image ({cost_label}, {dur_note}, Investigation DC {dc}): {flabel}.")
                return True

        # ---- 11. Meld into Stone ----
        if prefix == "spell-l3-meld-stone":
            mode, uid = parts[1], parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if mode == "exit":
                if caster is None or "melded_in_stone" not in caster.conditions:
                    raise ValueError("That hero is not melded into stone.")
                remove_status(caster, spell="meld_into_stone")
                caster.conditions = [c for c in caster.conditions if c != "melded_in_stone"]
                self._note_learned(f"{caster.name} steps out of the stone, ending Meld into Stone.")
                return True
            ok, reason = self._w5_caster_eligible(caster)
            if not ok:
                raise ValueError(reason or "That hero cannot cast Meld into Stone.")
            if mode == "ritual":
                if not can_cast_l3_ritual(caster, "meld_into_stone", slot.record if slot else None):
                    raise ValueError("That hero cannot cast Meld into Stone as a Ritual.")
                cost_desc = "10-min Ritual (no slot)"
                elapsed = RITUAL_EXTRA_ROUNDS + 1
                rank = 3
            elif mode == "slot":
                if not _unit_has_l3_spell(caster, "meld_into_stone"):
                    raise ValueError("Meld into Stone is not prepared.")
                rank, cost_desc = self._w5_spend_slot(caster, 3)
                elapsed = 1
            else:
                raise ValueError("Invalid Meld into Stone action.")
            _apply_l3_status(caster, caster, "meld_into_stone", ["melded_in_stone"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
            self._elapse(elapsed)
            self._note_learned(f"{caster.name} merges into stone with Meld into Stone ({cost_desc}, 8 hr — undetectable by nonmagical senses).")
            return True

        # ---- 12. Nondetection ----
        if prefix == "spell-l3-nondetection":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "nondetection"):
                raise ValueError(reason or "That hero cannot cast Nondetection.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "nondetection", "caster_id": uid}
                return True
            if op == "pick":
                kind_tag, tid = parts[3], parts[4]
                tkey = f"{kind_tag}:{tid}"
                if self._w5_nondetection_active_for(tkey):
                    raise ValueError("That target is already shielded by Nondetection.")
                gp_label = self._w5_gp_spend(NONDETECTION_COST_GP, "diamond dust")
                rank, cost_label = self._w5_spend_slot(caster, 3)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                self.equipment_state.setdefault("nondetection", {})[tkey] = {
                    "caster_id": uid,
                    "expires_round": self.elapsed_rounds + EIGHT_HOURS_ROUNDS,
                }
                if kind_tag == "unit" and tid in units:
                    _apply_l3_status(caster, units[tid], "nondetection", ["nondetection"], rounds=EIGHT_HOURS_ROUNDS, slot=rank)
                    tname = units[tid].name
                else:
                    tname = self._location().name
                self._note_learned(f"{caster.name} casts Nondetection ({cost_label}, {gp_label} consumed) on {tname} for 8 hours.")
                return True

        # ---- 13. Phantom Steed ----
        if prefix == "spell-l3-phantom-steed":
            mode, uid = parts[1], parts[2]
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if mode == "dismiss":
                steeds = self.equipment_state.get("phantom_steeds")
                if isinstance(steeds, dict):
                    steeds.pop(uid, None)
                self._note_learned(f"{caster.name if caster else 'The wizard'} dismisses the Phantom Steed.")
                return True
            ok, reason = self._w5_caster_eligible(caster)
            if not ok:
                raise ValueError(reason or "That hero cannot cast Phantom Steed.")
            if mode == "ritual":
                if not can_cast_l3_ritual(caster, "phantom_steed", slot.record if slot else None):
                    raise ValueError("That hero cannot cast Phantom Steed as a Ritual.")
                cost_desc = "11-min Ritual (no slot)"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            elif mode == "slot":
                if not _unit_has_l3_spell(caster, "phantom_steed"):
                    raise ValueError("Phantom Steed is not prepared.")
                _, cost_desc = self._w5_spend_slot(caster, 3)
                elapsed = ONE_MINUTE_ROUNDS
            else:
                raise ValueError("Invalid Phantom Steed action.")
            self._elapse(elapsed)
            self.equipment_state.setdefault("phantom_steeds", {})[uid] = {
                "caster_id": uid,
                "speed_feet": 100,
                "mph": 13,
                "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            }
            self._note_learned(f"{caster.name} summons a Phantom Steed ({cost_desc}, 1 hr, Speed 100 ft / 13 mph; vanishes if damaged).")
            return True

        # ---- 14. Create Food and Water ----
        if prefix == "spell-l3-food-water":
            uid = parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "create_food_and_water"):
                raise ValueError(reason or "That hero cannot cast Create Food and Water.")
            _, cost_label = self._w5_spend_slot(caster, 3)
            self._elapse(1)
            prov = self.equipment_state.setdefault("conjured_provisions", {"food_lb": 0, "water_gal": 0})
            prov["food_lb"] = int(prov.get("food_lb", 0)) + 45
            prov["water_gal"] = int(prov.get("water_gal", 0)) + 30
            prov["food_spoils_round"] = self.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS
            self._note_learned(
                f"{caster.name} casts Create Food and Water ({cost_label}): 45 lb of nourishing food (spoils in 24 hr) and 30 gallons of clean water appear."
            )
            return True

        # ---- 15. Glyph of Warding ----
        if prefix == "spell-l3-glyph":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "glyph_of_warding"):
                raise ValueError(reason or "That hero cannot cast Glyph of Warding.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "glyph_of_warding", "caster_id": uid}
                return True
            if op in {"explosive", "spell"}:
                payload, req_rank = parts[3], int(parts[4])
                gp_label = self._w5_gp_spend(GLYPH_OF_WARDING_COST_GP, "powdered diamond")
                rank, cost_label = self._w5_spend_slot(caster, 3, requested_rank=req_rank)
                dc = unit_spell_save_dc(caster, "glyph_of_warding")
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(ONE_HOUR_ROUNDS)
                if op == "explosive":
                    dice_n = 5 + max(0, rank - 3)
                    summary = f"Explosive Rune ({dice_n}d8 {payload.title()}, DC {dc})"
                    entry = {
                        "caster_id": uid,
                        "mode": "explosive_rune",
                        "damage_type": payload,
                        "slot_level": rank,
                        "dc": dc,
                        "summary": summary,
                    }
                else:
                    summary = f"Spell Glyph ({payload.replace('_', ' ').title()}, DC {dc})"
                    entry = {
                        "caster_id": uid,
                        "mode": "spell_glyph",
                        "stored_spell": payload,
                        "slot_level": rank,
                        "dc": dc,
                        "summary": summary,
                    }
                self.equipment_state.setdefault("glyphs_of_warding", {}).setdefault(self.location_id, []).append(entry)
                self._note_learned(f"{caster.name} inscribes a Glyph of Warding ({cost_label}, 1 hr, {gp_label} consumed): {summary}.")
                return True

        # ---- 16. Exploration Animate Dead ----
        if prefix == "spell-l3-animate-dead":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "animate_dead"):
                raise ValueError(reason or "That hero cannot cast Animate Dead.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "animate_dead", "caster_id": uid}
                return True
            if op == "pick":
                ukind, req_rank = parts[3], int(parts[4])
                rank, cost_label = self._w5_spend_slot(caster, 3, requested_rank=req_rank)
                cnt = animated_undead_count(rank)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(ONE_MINUTE_ROUNDS)
                bag = self.equipment_state.setdefault("animated_undead", {})
                prev = int((bag.get(uid) or {}).get("count", 0))
                bag[uid] = {
                    "caster_id": uid,
                    "kind": ukind,
                    "count": prev + cnt,
                    "expires_round": self.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS,
                }
                self._note_learned(f"{caster.name} casts Animate Dead ({cost_label}, 1 min) and animates {cnt} {ukind.title()}{'s' if cnt != 1 else ''} for 24 hours.")
                return True
            if op == "reassert":
                req_rank = int(parts[3])
                rank, cost_label = self._w5_spend_slot(caster, 3, requested_rank=req_rank)
                cap = animated_reassert_count(rank)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(ONE_MINUTE_ROUNDS)
                bag = self.equipment_state.setdefault("animated_undead", {})
                row = bag.get(uid) or {"caster_id": uid, "kind": "skeleton", "count": 0}
                renewed = min(int(row.get("count", 0)), cap)
                row["expires_round"] = self.elapsed_rounds + TWENTY_FOUR_HOURS_ROUNDS
                bag[uid] = row
                self._note_learned(f"{caster.name} casts Animate Dead ({cost_label}) to reassert 24-hour control over {renewed} Undead.")
                return True

        # ---- 17. Exploration Magic Circle ----
        if prefix == "spell-l3-magic-circle":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "magic_circle"):
                raise ValueError(reason or "That hero cannot cast Magic Circle.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "magic_circle", "caster_id": uid}
                return True
            if op == "pick":
                ctype, direction, req_rank = parts[3], parts[4], int(parts[5])
                gp_label = self._w5_gp_spend(MAGIC_CIRCLE_COST_GP, "salt and powdered silver")
                rank, cost_label = self._w5_spend_slot(caster, 3, requested_rank=req_rank)
                hrs = 1 + max(0, rank - 3)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(ONE_MINUTE_ROUNDS)
                self.equipment_state.setdefault("magic_circles", {})[self.location_id] = {
                    "caster_id": uid,
                    "creature_type": ctype,
                    "reversed": direction == "reverse",
                    "hours": hrs,
                    "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS * hrs,
                }
                dir_desc = "reversed (trapping inside)" if direction == "reverse" else "warding outward"
                self._note_learned(f"{caster.name} traces a Magic Circle ({cost_label}, {gp_label} consumed, {hrs} hr, {dir_desc}) vs {ctype.title()}.")
                return True

        # ---- 18. Exploration Plant Growth ----
        if prefix == "spell-l3-plant-growth":
            op, uid = parts[1], parts[2]
            caster = units.get(uid)
            ok, reason = self._w5_caster_eligible(caster)
            if not ok or not _unit_has_l3_spell(caster, "plant_growth"):
                raise ValueError(reason or "That hero cannot cast Plant Growth.")
            if op == "open":
                self.equipment_state["l3_prompt"] = {"kind": "plant_growth", "caster_id": uid}
                return True
            if op == "pick":
                mode = parts[3]
                if mode == "enrichment":
                    enriched = self.equipment_state.setdefault("enriched_locations", {})
                    if self.location_id in enriched:
                        raise ValueError("Plants here already benefited from Plant Growth this year.")
                    _, cost_label = self._w5_spend_slot(caster, 3)
                    self.equipment_state.pop("l3_prompt", None)
                    self._elapse(EIGHT_HOURS_ROUNDS)
                    enriched[self.location_id] = {"caster_id": uid, "days": 365}
                    self._note_learned(f"{caster.name} completes an 8-hour Plant Growth Enrichment ({cost_label}): half-mile harvests double for 365 days.")
                    return True
                _, cost_label = self._w5_spend_slot(caster, 3)
                self.equipment_state.pop("l3_prompt", None)
                self._elapse(1)
                self.equipment_state.setdefault("overgrown_locations", {})[self.location_id] = True
                self._note_learned(f"{caster.name} casts Plant Growth Overgrowth ({cost_label}): thick vegetation imposes 4 ft movement cost per 1 ft.")
                return True

        return False
