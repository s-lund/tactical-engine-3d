"""Exploration mixin for Wizard Scroll Transcription, Scroll Scribing.

Canonical sources (rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE):
- Wizard → Expanding and Replacing a Spellbook (p. 78) & Magic Items → Spell Scroll (p. 242)
- Equipment → Scribing Spell Scrolls (p. 103)
- Gnome → Rock Gnome Tinker (p. 85)
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from models import Unit, WorldActionView
from srd.c5_scrolls import (
    ROUNDS_PER_DAY,
    can_scribe_scroll,
    is_spell_scroll,
    make_scroll_stack,
    scroll_spell_id,
    transcribe_wizard_scroll,
    wizard_transcription_eligibility,
)
from srd.c5_species import unit_species_id, unit_species_lineage
from srd.c5_warlock import (
    is_warlock,
    magical_cunning_regain_count,
    pact_slot_profile,
)
from srd.classes import kit_of_kind
from srd.spell_access import SPELLS, grant_selection

if TYPE_CHECKING:
    from adventure.world import WorldSession


class W5ScrollsAndNewClassesWorld:
    """Exploration utility actions for Spell Scrolls, Wizard transcription, Warlock Magical Cunning, and Rock Gnome Tinker."""

    def _w5_scroll_and_class_actions(self: WorldSession) -> list[WorldActionView]:
        if self.mode != "explore" or self.quest_failed:
            return []
        actions: list[WorldActionView] = []
        units = self._resource_units()
        party_gp = self.currency

        for slot in self.party_slots:
            unit = units.get(slot.id)
            record = slot.record
            if unit is None or unit.hp <= 0 or unit.dead:
                continue

            # 1. Wizard Scroll Transcription (SRD pp. 78, 242)
            if record is not None and kit_of_kind(unit.kind, unit.class_kit) == "wizard":
                seen_scrolls: set[str] = set()
                for stack in record.carried:
                    sid = scroll_spell_id(stack.id)
                    if not sid or stack.qty <= 0 or sid in seen_scrolls:
                        continue
                    seen_scrolls.add(sid)
                    ok, reason, gp, _rounds, dc = wizard_transcription_eligibility(unit, sid, party_gp)
                    info = SPELLS[sid]
                    lvl = int(info["level"])
                    if lvl < 1 or "wizard" not in info.get("classes", []):
                        continue
                    actions.append(
                        WorldActionView(
                            id=f"transcribe_scroll:{slot.id}:{sid}",
                            label=f"Transcribe {info['name']} ({unit.name}, {gp} gp, {2 * lvl}h, Arcana DC {dc})",
                            verb="utility_spell",
                            enabled=ok,
                            reason=reason,
                        )
                    )

            # 2. Warlock L2 Magical Cunning in exploration (SRD p. 72)
            if is_warlock(unit) and unit.class_level >= 2 and unit.feature_uses.get("magical_cunning", 0) > 0:
                max_slots, rank = pact_slot_profile(unit.class_level)
                cur_slots = getattr(unit, f"spell_slots_{rank}", 0)
                regain = magical_cunning_regain_count(unit)
                actions.append(
                    WorldActionView(
                        id=f"warlock_magical_cunning:{slot.id}",
                        label=f"Magical Cunning ({unit.name}, regain {regain} L{rank} Pact slot)",
                        verb="utility_spell",
                        enabled=cur_slots < max_slots,
                        reason=None if cur_slots < max_slots else "Pact Magic slots are already full.",
                    )
                )

            # 3. Rock Gnome Tinker device (SRD p. 85)
            if unit_species_id(unit) == "gnome" and unit_species_lineage(unit) == "rock_gnome":
                active_devices = int(unit.feature_uses.get("rock_gnome_devices", 0))
                actions.append(
                    WorldActionView(
                        id=f"rock_gnome_tinker:{slot.id}",
                        label=f"Tinker Clockwork Device ({unit.name}, {active_devices}/3 active, 10m)",
                        verb="utility_spell",
                        enabled=active_devices < 3,
                        reason=None if active_devices < 3 else "Maximum of 3 clockwork devices already active.",
                    )
                )

        return actions

    def _w5_handle_scroll_or_class_action(self: WorldSession, action_id: str) -> bool:
        if action_id.startswith("transcribe_scroll:"):
            _, hero_id, spell_id = action_id.split(":", 2)
            self._do_transcribe_scroll(hero_id, spell_id)
            return True
        if action_id.startswith("scribe_scroll:"):
            _, hero_id, spell_id = action_id.split(":", 2)
            self._do_scribe_scroll(hero_id, spell_id)
            return True
        if action_id.startswith("warlock_magical_cunning:"):
            _, hero_id = action_id.split(":", 1)
            self._do_explore_magical_cunning(hero_id)
            return True
        if action_id.startswith("rock_gnome_tinker:"):
            _, hero_id = action_id.split(":", 1)
            self._do_rock_gnome_tinker(hero_id)
            return True
        return False

    def _do_transcribe_scroll(self: WorldSession, hero_id: str, spell_id: str) -> None:
        units = self._resource_units()
        unit = units.get(hero_id)
        slot = next((s for s in self.party_slots if s.id == hero_id), None)
        if unit is None or slot is None or slot.record is None:
            raise ValueError("Wizard hero not found.")
        record = slot.record
        stack = next((s for s in record.carried if scroll_spell_id(s.id) == spell_id and s.qty > 0), None)
        if stack is None:
            raise ValueError("That Spell Scroll is not carried by this Wizard.")
        ok, reason, gp, rounds, _dc = wizard_transcription_eligibility(unit, spell_id, self.currency)
        if not ok:
            raise ValueError(reason or "Cannot transcribe this scroll.")

        # Spend gold, advance time, destroy scroll regardless of check outcome (SRD pp. 78, 242).
        self.currency -= gp
        stack.qty -= 1
        if stack.qty <= 0:
            record.carried = [s for s in record.carried if s.qty > 0]
        self._elapse(rounds)

        result = transcribe_wizard_scroll(unit, spell_id, self.dice)
        if result.copied:
            if record.spell_selection is None:
                record.spell_selection = unit.spell_selection.model_copy(deep=True)
            elif spell_id not in record.spell_selection.spellbook:
                record.spell_selection.spellbook = [*record.spell_selection.spellbook, spell_id]
            grant_selection(unit)
            self._note_learned(
                f"{unit.name} spends {gp} gp and {2 * result.spell_level} hours copying {result.spell_name} "
                f"(Arcana {result.arcana_total} vs DC {result.dc} — succeeded!). Added to spellbook; scroll consumed."
            )
        else:
            self._note_learned(
                f"{unit.name} spends {gp} gp and {2 * result.spell_level} hours attempting to copy {result.spell_name} "
                f"(Arcana {result.arcana_total} vs DC {result.dc} — failed). The scroll is destroyed."
            )
        self._sync_party_unit(hero_id, unit)

    def _do_scribe_scroll(self: WorldSession, hero_id: str, spell_id: str) -> None:
        units = self._resource_units()
        unit = units.get(hero_id)
        slot = next((s for s in self.party_slots if s.id == hero_id), None)
        if unit is None or slot is None or slot.record is None:
            raise ValueError("Hero not found.")
        ok, reason, gp, days = can_scribe_scroll(unit, spell_id, self.currency)
        if not ok:
            raise ValueError(reason or "Cannot scribe this scroll.")
        self.currency -= gp
        self._elapse(days * ROUNDS_PER_DAY)
        existing = next((s for s in slot.record.carried if scroll_spell_id(s.id) == spell_id), None)
        if existing is not None:
            existing.qty += 1
        else:
            slot.record.carried.append(make_scroll_stack(spell_id, 1))
        self._note_learned(
            f"{unit.name} scribes Spell Scroll ({SPELLS[spell_id]['name']}) ({gp} gp, {days} day{'s' if days > 1 else ''})."
        )

    def _do_explore_magical_cunning(self: WorldSession, hero_id: str) -> None:
        units = self._resource_units()
        unit = units.get(hero_id)
        if unit is None or not is_warlock(unit) or unit.class_level < 2:
            raise ValueError("Magical Cunning requires a Level 2+ Warlock.")
        if unit.feature_uses.get("magical_cunning", 0) <= 0:
            raise ValueError("Magical Cunning already used (recharges on Long Rest).")
        max_slots, rank = pact_slot_profile(unit.class_level)
        cur = getattr(unit, f"spell_slots_{rank}", 0)
        if cur >= max_slots:
            raise ValueError("Pact Magic slots are already full.")
        unit.feature_uses["magical_cunning"] -= 1
        regain = magical_cunning_regain_count(unit)
        new_val = min(max_slots, cur + regain)
        setattr(unit, f"spell_slots_{rank}", new_val)
        self._elapse(10)  # 1-minute esoteric rite (SRD p. 72)
        self._sync_party_unit(hero_id, unit)
        self._note_learned(
            f"{unit.name} performs a 1-minute Magical Cunning rite and regains {new_val - cur} Level-{rank} Pact Magic slot(s) ({new_val}/{max_slots})."
        )

    def _do_rock_gnome_tinker(self: WorldSession, hero_id: str) -> None:
        units = self._resource_units()
        unit = units.get(hero_id)
        if unit is None or unit_species_id(unit) != "gnome" or unit_species_lineage(unit) != "rock_gnome":
            raise ValueError("Only a Rock Gnome can craft a clockwork Tinker device.")
        cur = int(unit.feature_uses.get("rock_gnome_devices", 0))
        if cur >= 3:
            raise ValueError("Maximum of 3 clockwork devices already active.")
        unit.feature_uses["rock_gnome_devices"] = cur + 1
        self._elapse(100)  # 10 minutes (SRD p. 85)
        self._sync_party_unit(hero_id, unit)
        self._note_learned(
            f"{unit.name} spends 10 minutes tinkering a Tiny clockwork fire-starter/music box ({cur + 1}/3 active, lasts 8 hours)."
        )

    def _sync_party_unit(self: WorldSession, hero_id: str, unit: Unit) -> None:
        if hero_id in self.party_combatants:
            self.party_combatants[hero_id] = unit
        self.party_hp[hero_id] = (unit.hp, unit.hp_max)
