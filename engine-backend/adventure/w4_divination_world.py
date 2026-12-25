"""Exploration consumers & two-step prompts for W4 Batch A (7 divination spells).

Canonical rules: Spell Descriptions (Augury p. 111, Comprehend Languages p. 117,
Detect Evil and Good p. 123, Detect Poison and Disease p. 123, Identify p. 142,
Locate Animals or Plants p. 144, Locate Object p. 145), Spellcasting → Rituals
(p. 104), and Wizard → Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf; attribution
in NOTICE.
"""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.status import remove_status, sync_status
from srd.w4_divination import (
    ONE_HOUR_ROUNDS,
    ONE_MINUTE_ROUNDS,
    TEN_MINUTES_ROUNDS,
    is_comprehend_languages_active,
)
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    item_magic_aura,
    spell_school,
    unit_ability_ids_readonly as granted_ability_ids_for,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    concentration: bool = False,
    slot: int = 0,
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


# Authored encounter creature types for Detect Evil and Good (SRD 5.2 p. 123).
_ENCOUNTER_SUPERNATURAL_TYPES: dict[str, tuple[str, str]] = {
    "encounter.kessel": ("Undead", "the drowned dead in the wheel pit"),
    "encounter.row_skeletons": ("Undead", "restless burial skeletons among the graves"),
    "encounter.ghoul": ("Undead", "a ravenous ghoul in the crypt"),
    "encounter.specter": ("Undead", "a freezing specter hanging above the winch shaft"),
    "encounter.vale": ("Undead", "animated skeletal servants guarding the sealed shaft"),
}

# Authored Beast encounters for Locate Animals or Plants (SRD 5.2 p. 144).
_ENCOUNTER_BEAST_KINDS: dict[str, tuple[str, str]] = {
    "encounter.dogs": ("dogs", "scavenger dogs"),
    "encounter.rats": ("rats", "swarms of rats"),
}

_LOCATE_OBJECT_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("keys", "Keys (strongbox, wheel, crypt, pen keys)"),
    ("documents", "Ledgers & Documents"),
    ("magic_items", "Magic Items (wands, potions)"),
    ("treasure", "Treasure, Seals & Holy Symbols"),
    ("tools", "Tools, Lanterns & Weapons"),
)

_LOCATE_NATURE_KINDS: tuple[tuple[str, str], ...] = (
    ("dogs", "Dogs / Canines (Beast)"),
    ("rats", "Rats / Rodents (Beast)"),
    ("any_beast", "Nearest Wild Beast (any kind)"),
    ("plant_creatures", "Plant Creatures (Awakened Trees, Blights)"),
    ("wild_plants", "Medicinal Herbs, Moss & River Reeds (nonmagical plants)"),
)


def _item_category_matches(item_id: str, item_name: str, item_type: str, srd_ref: str | None, category: str) -> bool:
    low_id = item_id.lower()
    low_name = (item_name or "").lower()
    low_type = (item_type or "").lower()
    if category == "keys":
        return "key" in low_id or "key" in low_name
    if category == "documents":
        return any(k in low_id or k in low_name for k in ("ledger", "journal", "letter", "note", "document", "scroll"))
    if category == "magic_items":
        return item_magic_aura(item_id, srd_ref) is not None or low_id in {"item.wand", "item.potion_healing"}
    if category == "treasure":
        return any(k in low_id or k in low_name for k in ("silver", "gold", "purse", "grave_goods", "seal", "holy_symbol", "sphere"))
    if category == "tools":
        return any(k in low_id or k in low_name or k in low_type for k in ("pry_bar", "crowbar", "lantern", "tool", "weapon", "sword", "dagger", "axe", "mace", "bow"))
    return False


def _container_is_lead_lined(container) -> bool:
    cid = (getattr(container, "id", "") or "").lower()
    return "lead" in cid


def _bfs_paths(ir, start_id: str) -> dict[str, list[str]]:
    """Shortest path (list of location IDs excluding start) from start_id across IR exits."""
    paths: dict[str, list[str]] = {start_id: []}
    q: deque[str] = deque([start_id])
    while q:
        cur = q.popleft()
        try:
            loc = ir.location(cur)
        except Exception:
            continue
        for ex in loc.exits:
            nxt = ex.to
            if nxt not in paths:
                paths[nxt] = paths[cur] + [nxt]
                q.append(nxt)
    return paths


class W4DivinationWorld:
    """Mixin on WorldSession (via W4SpellsWorld) for Batch A exploration spells."""

    def _w4_batch_a_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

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

            # 1. Detect Evil and Good (L1 slot only; NOT a Ritual, Conc 10 min)
            if "detect_evil_and_good" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "detect_evil_and_good", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-evil-good:slot:{caster.id}",
                        label=f"Cast Detect Evil and Good ({caster.name}, {cost_label}, Conc 10 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )

            # 2. Detect Poison and Disease (L1 slot & 10-min Ritual, Conc 10 min)
            if "detect_poison_and_disease" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "detect_poison_and_disease", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-poison:slot:{caster.id}",
                        label=f"Cast Detect Poison and Disease ({caster.name}, {cost_label}, Conc 10 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "detect_poison_and_disease", slot.record):
                prefix = "Ritual" if "detect_poison_and_disease" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-detect-poison:ritual:{caster.id}",
                        label=f"{prefix}: Detect Poison and Disease ({caster.name}, 10 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 3. Comprehend Languages (L1 slot & 10-min Ritual, 1 hr, no Conc)
            has_cl_prep = "comprehend_languages" in granted
            has_cl_ritual = can_cast_ritual(caster, "comprehend_languages", slot.record)
            if has_cl_prep or has_cl_ritual:
                if is_comprehend_languages_active(caster):
                    rows.append(
                        WorldActionView(
                            id=f"spell-comprehend-lang:active:{caster.id}",
                            label=f"Comprehend Languages ({caster.name})",
                            verb="utility_spell",
                            enabled=False,
                            reason="Already active (1-hour duration).",
                        )
                    )
                else:
                    if has_cl_prep:
                        ok, slot_reason, cost_label = self._w4_slot_status(caster, "comprehend_languages", 1)
                        rows.append(
                            WorldActionView(
                                id=f"spell-comprehend-lang:slot:{caster.id}",
                                label=f"Cast Comprehend Languages ({caster.name}, {cost_label}, 1 hr)",
                                verb="utility_spell",
                                enabled=eligible and ok,
                                reason=elig_reason or slot_reason,
                            )
                        )
                    if has_cl_ritual:
                        prefix = "Ritual" if has_cl_prep else "Ritual Adept"
                        rows.append(
                            WorldActionView(
                                id=f"spell-comprehend-lang:ritual:{caster.id}",
                                label=f"{prefix}: Comprehend Languages ({caster.name}, 10 min, 1 hr, no slot)",
                                verb="utility_spell",
                                enabled=eligible,
                                reason=elig_reason,
                            )
                        )

            # 4. Identify (Two-step prompt: L1 slot 1 min or 11-min Ritual; pearl assumed owned per A1)
            has_id_prep = "identify" in granted
            has_id_ritual = can_cast_ritual(caster, "identify", slot.record)
            if has_id_prep:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "identify", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-identify-open:slot:{caster.id}",
                        label=f"Identify… ({caster.name}, {cost_label}, 1 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if has_id_ritual:
                prefix = "Ritual" if has_id_prep else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-identify-open:ritual:{caster.id}",
                        label=f"{prefix}: Identify… ({caster.name}, 11 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 5. Augury (Two-step prompt: L2 slot 1 min or 11-min Ritual; tokens assumed owned per A1)
            has_aug_prep = "augury" in granted
            has_aug_ritual = can_cast_ritual(caster, "augury", slot.record)
            if has_aug_prep:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "augury", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-augury-open:slot:{caster.id}",
                        label=f"Augury… ({caster.name}, {cost_label}, 1 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if has_aug_ritual:
                prefix = "Ritual" if has_aug_prep else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-augury-open:ritual:{caster.id}",
                        label=f"{prefix}: Augury… ({caster.name}, 11 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 6. Locate Object (Two-step prompt: L2 slot only; NOT a Ritual, Conc 10 min)
            if "locate_object" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "locate_object", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-locate-object-open:slot:{caster.id}",
                        label=f"Locate Object… ({caster.name}, {cost_label}, Conc 10 min)",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )

            # 7. Locate Animals or Plants (Two-step prompt: L2 slot or 10-min Ritual)
            has_lap_prep = "locate_animals_or_plants" in granted
            has_lap_ritual = can_cast_ritual(caster, "locate_animals_or_plants", slot.record)
            if has_lap_prep:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "locate_animals_or_plants", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-locate-nature-open:slot:{caster.id}",
                        label=f"Locate Animals or Plants… ({caster.name}, {cost_label})",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if has_lap_ritual:
                prefix = "Ritual" if has_lap_prep else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-locate-nature-open:ritual:{caster.id}",
                        label=f"{prefix}: Locate Animals or Plants… ({caster.name}, 10 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

        return rows

    def _w4_prompt_view(self: WorldSession) -> WorldPromptView | None:
        """Build the live backend-owned two-step prompt view (or None)."""
        spec = getattr(self, "_utility_prompt", None)
        if self.mode != "explore" or self.dialogue_node:
            return None
        if not spec:
            if hasattr(self, "_w5_l3_prompt_view"):
                return self._w5_l3_prompt_view()
            return None
        kind = spec.get("kind")
        mode = spec.get("mode", "slot")
        uid = spec.get("caster_id", "")
        units = self._resource_units()
        caster = units.get(uid)
        if caster is None or not self._w4_caster_eligible(caster):
            self._utility_prompt = None
            return None

        if kind == "identify":
            options = self._w4_identify_options(uid, mode)
            cost_desc = "11-min Ritual (no slot)" if mode == "ritual" else "1-min cast (L1 slot)"
            return WorldPromptView(
                id=f"identify:{mode}:{uid}",
                title=f"Identify — {caster.name}",
                description=(
                    f"Touch an object to learn its magic properties, Attunement, charges, and ongoing spells, "
                    f"or touch a party member to sense ongoing spells affecting them ({cost_desc}). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "augury":
            options = self._w4_augury_options(uid, mode)
            prior = caster.feature_uses.get("augury_casts", 0)
            risk_pct = min(100, prior * 25)
            risk_note = (
                f" Warning: {risk_pct}% cumulative chance of no answer before your next Long Rest."
                if prior > 0
                else " First casting since Long Rest (guaranteed answer)."
            )
            cost_desc = "11-min Ritual (no slot)" if mode == "ritual" else "1-min cast (L2 slot)"
            return WorldPromptView(
                id=f"augury:{mode}:{uid}",
                title=f"Augury — {caster.name}",
                description=(
                    f"Choose a course of action planned within the next 30 minutes to receive a Weal/Woe omen "
                    f"({cost_desc}).{risk_note} Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "locate_object":
            options = [
                WorldActionView(
                    id=f"spell-locate-object-pick:{uid}:{cat_id}",
                    label=label,
                    verb="utility_prompt",
                    enabled=True,
                )
                for cat_id, label in _LOCATE_OBJECT_CATEGORIES
            ]
            return WorldPromptView(
                id=f"locate_object:slot:{uid}",
                title=f"Locate Object — {caster.name}",
                description=(
                    "Choose the kind of object to sense within 1,000 feet (L2 slot, Concentration 10 min; "
                    "blocked by any thickness of lead). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "locate_nature":
            cost_desc = "10-min Ritual (no slot)" if mode == "ritual" else "L2 slot"
            options = [
                WorldActionView(
                    id=f"spell-locate-nature-pick:{mode}:{uid}:{target_id}",
                    label=label,
                    verb="utility_prompt",
                    enabled=True,
                )
                for target_id, label in _LOCATE_NATURE_KINDS
            ]
            return WorldPromptView(
                id=f"locate_nature:{mode}:{uid}",
                title=f"Locate Animals or Plants — {caster.name}",
                description=(
                    f"Choose a kind of Beast, Plant creature, or nonmagical plant to sense within 5 miles "
                    f"({cost_desc}). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if hasattr(self, "_w4_batch_b_prompt_view"):
            res = self._w4_batch_b_prompt_view()
            if res is not None:
                return res
        if hasattr(self, "_w4_batch_c_prompt_view"):
            res = self._w4_batch_c_prompt_view()
            if res is not None:
                return res
        if hasattr(self, "_w4_batch_d_prompt_view"):
            res = self._w4_batch_d_prompt_view()
            if res is not None:
                return res
        if hasattr(self, "_w4_batch_e_prompt_view"):
            res = self._w4_batch_e_prompt_view()
            if res is not None:
                return res
        if hasattr(self, "_w5_l3_prompt_view"):
            return self._w5_l3_prompt_view()
        return None

    def _w4_prompt_actions(self: WorldSession) -> list[WorldActionView]:
        prompt = self._w4_prompt_view()
        if prompt is None:
            return []
        return [
            *prompt.options,
            WorldActionView(
                id=prompt.cancel_action_id,
                label="Cancel",
                verb="utility_prompt",
                enabled=True,
            ),
        ]

    # ------------------------------------------------------------------
    # Option builders for two-step prompts
    # ------------------------------------------------------------------

    def _w4_identify_options(self: WorldSession, uid: str, mode: str) -> list[WorldActionView]:
        options: list[WorldActionView] = []
        seen_items: set[str] = set()
        loc = self._location()

        # 1) Carried adventure inventory items
        for item_id, qty in sorted(self.inventory.items()):
            if qty <= 0 or item_id in seen_items:
                continue
            seen_items.add(item_id)
            name = self.item_names.get(item_id, item_id.replace("item.", "").replace("_", " ").title())
            options.append(
                WorldActionView(
                    id=f"spell-identify-pick:{mode}:{uid}:item:{item_id}",
                    label=f"Object: {name} (carried)",
                    verb="utility_prompt",
                    enabled=True,
                )
            )
        # 2) Magic items in personal stashes (e.g. Potion of Healing / Wand of Magic Missiles)
        for slot in self.party_slots:
            if slot.record:
                for st in slot.record.stash:
                    if st.id in seen_items:
                        continue
                    if item_magic_aura(st.id) is not None:
                        seen_items.add(st.id)
                        label = item_magic_aura(st.id)[0]
                        options.append(
                            WorldActionView(
                                id=f"spell-identify-pick:{mode}:{uid}:item:{st.id}",
                                label=f"Object: {label} ({slot.name}'s stash)",
                                verb="utility_prompt",
                                enabled=True,
                            )
                        )
        # 3) Ground items at current location
        for item_id in sorted(self.ground.get(loc.id, set())):
            if item_id in seen_items:
                continue
            seen_items.add(item_id)
            name = self.item_names.get(item_id, item_id.replace("item.", "").replace("_", " ").title())
            options.append(
                WorldActionView(
                    id=f"spell-identify-pick:{mode}:{uid}:item:{item_id}",
                    label=f"Object: {name} (on the ground here)",
                    verb="utility_prompt",
                    enabled=True,
                )
            )
        # 4) Party members (creature mode of Identify, SRD p. 142)
        units = self._resource_units()
        for slot in self.party_slots:
            hero = units.get(slot.id)
            if hero is None or hero.dead:
                continue
            options.append(
                WorldActionView(
                    id=f"spell-identify-pick:{mode}:{uid}:unit:{hero.id}",
                    label=f"Creature: {hero.name} (check ongoing spells)",
                    verb="utility_prompt",
                    enabled=True,
                )
            )
        return options

    def _w4_location_label(self: WorldSession, loc_id: str) -> str:
        """Discovery-safe room label matching the current SiteMapView (no spoilers)."""
        site_map = self._site_map_view()
        if site_map is not None:
            for node in site_map.nodes:
                if node.id == loc_id:
                    return node.name
        return self.ir.location(loc_id).name

    def _w4_augury_options(self: WorldSession, uid: str, mode: str) -> list[WorldActionView]:
        loc = self._location()
        options: list[WorldActionView] = []
        for ex in loc.exits:
            dest_label = self._w4_location_label(ex.to)
            blocked = self._blocked(ex.blocked_by)
            suffix = " (currently blocked)" if blocked else ""
            options.append(
                WorldActionView(
                    id=f"spell-augury-pick:{mode}:{uid}:exit:{ex.to}",
                    label=f"Go to {dest_label}{suffix}",
                    verb="utility_prompt",
                    enabled=True,
                )
            )
        for ref in loc.contains:
            if ref.startswith("container.") and ref not in self.opened:
                container = self.ir.container(ref)
                if (container.hidden_under or container.perception_dc) and ref not in self.revealed_containers:
                    continue
                cname = ref.replace("container.", "").replace("_", " ").title()
                options.append(
                    WorldActionView(
                        id=f"spell-augury-pick:{mode}:{uid}:container:{ref}",
                        label=f"Open {cname}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            elif ref.startswith("obstacle.") and ref not in self.open_obstacles:
                oname = ref.replace("obstacle.", "").replace("_", " ").title()
                options.append(
                    WorldActionView(
                        id=f"spell-augury-pick:{mode}:{uid}:obstacle:{ref}",
                        label=f"Tackle {oname}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
        options.append(
            WorldActionView(
                id=f"spell-augury-pick:{mode}:{uid}:rest:here",
                label=f"Rest here in {loc.name}",
                verb="utility_prompt",
                enabled=True,
            )
        )
        return options

    # ------------------------------------------------------------------
    # Action dispatcher for Batch A
    # ------------------------------------------------------------------

    def _w4_batch_a_action(self: WorldSession, action_id: str) -> bool:
        """Handle Batch A exploration actions. Returns True if handled."""
        if action_id == "spell-prompt:cancel":
            self._utility_prompt = None
            return True

        units = self._resource_units()

        # 1. Detect Evil and Good (slot only)
        if action_id.startswith("spell-detect-evil-good:slot:"):
            uid = action_id.removeprefix("spell-detect-evil-good:slot:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "detect_evil_and_good" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Detect Evil and Good right now.")
            cost_note = self._w4_spend_slot_or_free(caster, "detect_evil_and_good", 1)
            self._elapse(1)
            self._w4_end_concentration(caster)
            caster.concentrating_ability = "detect_evil_and_good"
            caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_status(
                caster,
                caster,
                "detect_evil_and_good",
                ["detect_evil_and_good"],
                concentration=True,
                rounds=TEN_MINUTES_ROUNDS,
                slot=1,
            )
            report = self._w4_detect_evil_good_scan()
            self._note_learned(f"{caster.name} casts Detect Evil and Good ({cost_note}): {report}")
            return True

        # 2. Detect Poison and Disease (slot or 10-min Ritual)
        if action_id.startswith("spell-detect-poison:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Detect Poison and Disease right now.")
            if mode == "slot":
                if "detect_poison_and_disease" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Detect Poison and Disease prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "detect_poison_and_disease", 1)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "detect_poison_and_disease", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Detect Poison and Disease as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Detect Poison and Disease mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Detect Poison and Disease completes.")
                return True
            self._w4_end_concentration(caster)
            caster.concentrating_ability = "detect_poison_and_disease"
            caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_status(
                caster,
                caster,
                "detect_poison_and_disease",
                ["detect_poison_and_disease"],
                concentration=True,
                rounds=TEN_MINUTES_ROUNDS,
                slot=1,
            )
            report = self._w4_detect_poison_scan()
            self._note_learned(f"{caster.name} casts Detect Poison and Disease ({cost_note}): {report}")
            return True

        # 3. Comprehend Languages (slot or 10-min Ritual, 1 hr, no Conc)
        if action_id.startswith("spell-comprehend-lang:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Comprehend Languages right now.")
            if mode == "slot":
                if "comprehend_languages" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Comprehend Languages prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "comprehend_languages", 1)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "comprehend_languages", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Comprehend Languages as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Comprehend Languages mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Comprehend Languages completes.")
                return True
            _apply_status(
                caster,
                caster,
                "comprehend_languages",
                ["comprehend_languages"],
                rounds=ONE_HOUR_ROUNDS,
                slot=1,
            )
            report = self._w4_comprehend_languages_report()
            self._note_learned(f"{caster.name} casts Comprehend Languages ({cost_note}, 1 hour): {report}")
            return True

        # 4. Identify — step 1 (open prompt, 0 spend) & step 2 (resolve)
        if action_id.startswith("spell-identify-open:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Identify right now.")
            if mode == "slot":
                ok, why, _ = self._w4_slot_status(caster, "identify", 1)
                if "identify" not in granted_ability_ids_for(caster) or not ok:
                    raise ValueError(why or "Identify is not available.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "identify", slot.record if slot else None):
                    raise ValueError("Identify cannot be cast as a Ritual by this hero.")
            else:
                raise ValueError("Invalid Identify mode.")
            self._utility_prompt = {"kind": "identify", "mode": mode, "caster_id": uid}
            return True

        if action_id.startswith("spell-identify-pick:"):
            _, mode, uid, target_kind, target_id = action_id.split(":", 4)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Identify right now.")
            if mode == "slot":
                if "identify" not in granted_ability_ids_for(caster):
                    raise ValueError("Identify is not prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "identify", 1)
                elapsed = ONE_MINUTE_ROUNDS
            elif mode == "ritual":
                if not can_cast_ritual(caster, "identify", slot.record if slot else None):
                    raise ValueError("Identify cannot be cast as a Ritual by this hero.")
                cost_note = "11-minute Ritual, no slot"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Identify mode.")
            self._utility_prompt = None
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Identify completes.")
                return True
            report = self._w4_identify_target(target_kind, target_id)
            self._note_learned(f"{caster.name} casts Identify ({cost_note}): {report}")
            return True

        # 5. Augury — step 1 (open prompt, 0 spend) & step 2 (resolve)
        if action_id.startswith("spell-augury-open:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Augury right now.")
            if mode == "slot":
                ok, why, _ = self._w4_slot_status(caster, "augury", 2)
                if "augury" not in granted_ability_ids_for(caster) or not ok:
                    raise ValueError(why or "Augury is not available.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "augury", slot.record if slot else None):
                    raise ValueError("Augury cannot be cast as a Ritual by this hero.")
            else:
                raise ValueError("Invalid Augury mode.")
            self._utility_prompt = {"kind": "augury", "mode": mode, "caster_id": uid}
            return True

        if action_id.startswith("spell-augury-pick:"):
            _, mode, uid, target_kind, target_id = action_id.split(":", 4)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Augury right now.")
            if mode == "slot":
                if "augury" not in granted_ability_ids_for(caster):
                    raise ValueError("Augury is not prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "augury", 2)
                elapsed = ONE_MINUTE_ROUNDS
            elif mode == "ritual":
                if not can_cast_ritual(caster, "augury", slot.record if slot else None):
                    raise ValueError("Augury cannot be cast as a Ritual by this hero.")
                cost_note = "11-minute Ritual, no slot"
                elapsed = ONE_MINUTE_ROUNDS + RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Augury mode.")
            self._utility_prompt = None
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Augury completes.")
                return True
            prior = caster.feature_uses.get("augury_casts", 0)
            caster.feature_uses["augury_casts"] = prior + 1
            course_label, omen_name, omen_meaning = self._w4_augury_evaluate(target_kind, target_id)
            if prior > 0:
                fail_pct = min(100, prior * 25)
                roll = self.dice.roll(1, 100)
                if roll <= fail_pct:
                    self._note_learned(
                        f"{caster.name} casts Augury ({cost_note}) on '{course_label}': "
                        f"the divinatory tokens fall silent — no answer ({fail_pct}% cumulative chance "
                        f"after {prior} prior casting{'s' if prior != 1 else ''} since Long Rest)."
                    )
                    return True
            self._note_learned(
                f"{caster.name} casts Augury ({cost_note}) on '{course_label}': "
                f"Omen — {omen_name} ({omen_meaning})."
            )
            return True

        # 6. Locate Object — step 1 (open prompt, 0 spend) & step 2 (resolve)
        if action_id.startswith("spell-locate-object-open:slot:"):
            uid = action_id.removeprefix("spell-locate-object-open:slot:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "locate_object" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Locate Object right now.")
            ok, why, _ = self._w4_slot_status(caster, "locate_object", 2)
            if not ok:
                raise ValueError(why or "No 2nd-level spell slots remaining.")
            self._utility_prompt = {"kind": "locate_object", "mode": "slot", "caster_id": uid}
            return True

        if action_id.startswith("spell-locate-object-pick:"):
            _, uid, category = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "locate_object" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Locate Object right now.")
            cost_note = self._w4_spend_slot_or_free(caster, "locate_object", 2)
            self._utility_prompt = None
            self._elapse(1)
            self._w4_end_concentration(caster)
            caster.concentrating_ability = "locate_object"
            caster.concentration_rounds_left = TEN_MINUTES_ROUNDS
            caster.concentration_target_ids = [caster.id]
            _apply_status(
                caster,
                caster,
                "locate_object",
                ["locate_object"],
                concentration=True,
                rounds=TEN_MINUTES_ROUNDS,
                slot=2,
            )
            report = self._w4_locate_object_scan(category)
            self._note_learned(f"{caster.name} casts Locate Object ({cost_note}, Conc 10 min): {report}")
            return True

        # 7. Locate Animals or Plants — step 1 (open prompt, 0 spend) & step 2 (resolve)
        if action_id.startswith("spell-locate-nature-open:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Locate Animals or Plants right now.")
            if mode == "slot":
                ok, why, _ = self._w4_slot_status(caster, "locate_animals_or_plants", 2)
                if "locate_animals_or_plants" not in granted_ability_ids_for(caster) or not ok:
                    raise ValueError(why or "Locate Animals or Plants is not available.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "locate_animals_or_plants", slot.record if slot else None):
                    raise ValueError("Locate Animals or Plants cannot be cast as a Ritual by this hero.")
            else:
                raise ValueError("Invalid Locate Animals or Plants mode.")
            self._utility_prompt = {"kind": "locate_nature", "mode": mode, "caster_id": uid}
            return True

        if action_id.startswith("spell-locate-nature-pick:"):
            _, mode, uid, kind_key = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Locate Animals or Plants right now.")
            if mode == "slot":
                if "locate_animals_or_plants" not in granted_ability_ids_for(caster):
                    raise ValueError("Locate Animals or Plants is not prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "locate_animals_or_plants", 2)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "locate_animals_or_plants", slot.record if slot else None):
                    raise ValueError("Locate Animals or Plants cannot be cast as a Ritual by this hero.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Locate Animals or Plants mode.")
            self._utility_prompt = None
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Locate Animals or Plants completes.")
                return True
            report = self._w4_locate_nature_scan(kind_key)
            self._note_learned(f"{caster.name} casts Locate Animals or Plants ({cost_note}): {report}")
            return True

        return False

    # ------------------------------------------------------------------
    # Exploration scan & evaluation helpers
    # ------------------------------------------------------------------

    def _w4_detect_evil_good_scan(self: WorldSession) -> str:
        """Detect Evil and Good (SRD 5.2 p. 123) exploration scan."""
        loc = self._location()
        findings: list[str] = []

        # 1) Uncleared encounter here
        enc = self.ir.encounter_at(loc.id)
        if enc and enc.id not in self.cleared_encounters:
            info = _ENCOUNTER_SUPERNATURAL_TYPES.get(enc.id)
            if info:
                findings.append(f"{info[0]} presence here ({info[1]}).")

        # 2) Active party familiar spirit (Fey / Celestial / Fiend) & masked party members
        from srd.w4_divination import DETECT_EVIL_GOOD_TYPES
        from srd.w4_wards import effective_creature_type

        for unit in self._resource_units().values():
            fstate = unit.familiar_state or {}
            if fstate.get("active") and not fstate.get("dismissed"):
                ctype = str(fstate.get("creature_type", "fey")).title()
                findings.append(f"{ctype} spirit beside {unit.name} (Owl familiar).")
            eff_type = effective_creature_type(unit)
            if eff_type in DETECT_EVIL_GOOD_TYPES:
                findings.append(f"{eff_type.title()} presence sensed on {unit.name}.")

        # 3) Reusable Hallow consecration hook
        hallow_flag = (
            getattr(loc, "hallow", None)
            or ("flag.hallow" in self.flags)
            or (f"flag.hallow.{loc.id}" in self.flags)
        )
        if hallow_flag:
            findings.append("A Hallow consecration is active in this area.")
        else:
            findings.append("No Hallow effect is active here.")

        if len(findings) == 1:
            return (
                "No Aberrations, Celestials, Elementals, Fey, Fiends, or Undead are sensed within 30 feet. "
                + findings[0]
            )
        return " ".join(findings)

    def _w4_detect_poison_scan(self: WorldSession) -> str:
        """Detect Poison and Disease (SRD 5.2 p. 123) exploration scan."""
        from srd.traps import SRD_TRAPS

        loc = self._location()
        findings: list[str] = []

        # 1) Armed typed poison traps at current location
        for trap in self._typed_traps_at():
            if self._typed_trap_state(trap.id)["status"] != "armed":
                continue
            spec = SRD_TRAPS[trap.kind]
            has_poison = (
                spec.condition == "poisoned"
                or any(
                    d.damage_type == "poison"
                    for d in (spec.primary_damage_by_tier or {}).values()
                )
            )
            if has_poison:
                title = trap.label or spec.name
                findings.append(f"Poison mechanism detected here: {title} ({spec.nature}).")

        # 2) Poisoned or diseased party members
        for unit in self._resource_units().values():
            if "poisoned" in unit.conditions:
                findings.append(f"{unit.name} is afflicted by the Poisoned condition.")
            for cond in unit.conditions:
                if "contagion" in cond or "disease" in cond:
                    findings.append(f"{unit.name} bears a magical contagion ({cond.replace('_', ' ')}).")

        # 3) Reusable authored room poison/contagion hooks
        for note in getattr(loc, "poisons", None) or ():
            findings.append(f"Poison detected: {note}")
        for note in getattr(loc, "contagions", None) or ():
            findings.append(f"Magical contagion detected: {note}")

        # 4) Sealed lead box shielding disclosure (SRD p. 123: thin sheet of lead blocks the spell)
        if "container.lead_box" in loc.contains and "container.lead_box" not in self.opened:
            findings.append(
                "A thin sheet of lead encases the sealed burial box here, blocking the spell from reading inside it."
            )

        if not findings:
            return "No poisons, venomous creatures, or magical contagions are sensed within 30 feet."
        return " ".join(findings)

    def _w4_comprehend_languages_report(self: WorldSession) -> str:
        """Comprehend Languages (SRD 5.2 p. 117): literal translation hook, never decodes ciphers."""
        loc = self._location()
        notes: list[str] = []

        # Reusable authored foreign-language / cipher hook on current location or clues
        for clue_id in sorted(self.clues):
            clue = next((c for c in self.ir.clues if c.id == clue_id), None)
            if clue is None:
                continue
            lang = getattr(clue, "language", None)
            if getattr(clue, "is_cipher", False):
                notes.append(
                    f"'{clue.id}' uses secret symbols or a cipher — Comprehend Languages does not decode secret messages."
                )
            elif lang and str(lang).lower() != "common":
                translated = getattr(clue, "translated_text", None) or clue.text
                notes.append(f"Translated from {lang}: {translated}")

        loc_lang = getattr(loc, "language", None)
        if getattr(loc, "is_cipher", False):
            notes.append(
                "The markings here are secret symbols or a cipher — Comprehend Languages does not decode secret messages."
            )
        elif loc_lang and str(loc_lang).lower() != "common":
            translated = getattr(loc, "translated_text", None) or f"You read the {loc_lang} inscription literally."
            notes.append(translated)

        if notes:
            return " ".join(notes)
        return (
            "For 1 hour you understand the literal meaning of any spoken, signed, or touched written language "
            "(1 minute per page; does not decode symbols or secret messages). "
            "All nearby speech and writings here are already in Common."
        )

    def _w4_identify_target(self: WorldSession, target_kind: str, target_id: str) -> str:
        """Identify (SRD 5.2 p. 142): object properties/charges/spells or creature ongoing spells."""
        if target_kind == "unit":
            hero = self._resource_units().get(target_id)
            if hero is None:
                raise ValueError("That creature is not here to touch.")
            ongoing: list[str] = []
            for src in hero.status_sources:
                sp = src.get("spell")
                if not sp:
                    continue
                label = sp.replace("_", " ").title()
                school = spell_school(sp)
                rounds = src.get("rounds", 0)
                dur = f", ~{max(1, (rounds + 9) // 10)} min left" if rounds > 0 else ""
                school_part = f" ({school})" if school else ""
                entry = f"{label}{school_part}{dur}"
                if entry not in ongoing:
                    ongoing.append(entry)
            if hero.timed_conditions.get("unseen_servant_explore", 0) > 0:
                mins = max(1, (hero.timed_conditions["unseen_servant_explore"] + 9) // 10)
                ongoing.append(f"Unseen Servant (Conjuration, ~{mins} min left)")
            if not ongoing:
                return f"You touch {hero.name}: no ongoing spells are currently affecting them."
            return f"You touch {hero.name} — ongoing spells: {'; '.join(ongoing)}."

        if target_kind != "item":
            raise ValueError("Choose a valid object or creature to touch.")

        # Exact SRD 5.2 magic item identifications (respecting Arcanist's Magic Aura False Aura)
        fa = self._w4_false_aura_for(target_id) if hasattr(self, "_w4_false_aura_for") else None
        if fa == "nonmagical":
            display_name = self.item_names.get(
                target_id, target_id.replace("item.", "").replace("_", " ").title()
            )
            return (
                f"{display_name}: registers as nonmagical (no magical aura detected)."
            )
        item = next((i for i in self.ir.items if i.id == target_id), None)
        srd_ref = item.srd_ref if item else None
        aura = item_magic_aura(target_id, srd_ref)
        if target_id in {"item.wand", "wand_magic_missiles"} or (aura and aura[0] == "Wand of Magic Missiles"):
            charges = self.wand_charges if self.wand_charges is not None else 7
            return (
                f"Wand of Magic Missiles (Uncommon, Evocation, no Attunement): currently holds {charges}/7 charges. "
                "Take a Magic action to expend 1–3 charges and cast Magic Missile (1st–3rd level; automatic Force darts). "
                "Regains 1d6+1 charges daily at dawn; if the last charge is expended, roll d20 — on a 1, the wand crumbles to ash."
            )
        if target_id in {"item.potion_healing", "potion_healing"} or (aura and aura[0] == "Potion of Healing"):
            return (
                "Potion of Healing (Common, Abjuration, no Attunement, consumable): "
                "Take a Bonus Action to drink or administer to a creature within 5 feet, restoring 2d4+2 Hit Points."
            )
        if target_id == "item.sphere":
            return (
                "The Grey Sphere: no spell properties, Attunement requirement, charges, ongoing spells, "
                "or creating spell register — only a heavy, inert stillness."
            )
        display_name = self.item_names.get(
            target_id, target_id.replace("item.", "").replace("_", " ").title()
        )
        if fa:
            return (
                f"{display_name}: radiates a {fa.title()} magical aura, though no command word, "
                "charges, or Attunement requirements register."
            )
        return (
            f"{display_name}: nonmagical object. No magic item properties, Attunement, charges, "
            "or ongoing spells are detected."
        )

    def _w4_augury_evaluate(self: WorldSession, target_kind: str, target_id: str) -> tuple[str, str, str]:
        """Deterministic backend omen (SRD 5.2 p. 111) from live adventure state."""
        loc = self._location()
        good = False
        bad = False

        if target_kind == "exit":
            dest = self.ir.location(target_id)
            label = f"Go to {self._w4_location_label(dest.id)}"
            enc = self.ir.encounter_at(dest.id)
            if enc and enc.id not in self.cleared_encounters:
                bad = True
                if self.equipment_state.get("alerted", {}).get(enc.id):
                    # Alerted encounter is an unambiguous immediate threat.
                    good = False
            # Check traps at destination
            for ref in dest.contains:
                if ref.startswith("container.") and ref not in self.opened:
                    c = self.ir.container(ref)
                    if c.trap_damage and ref not in self.equipment_state["traps"]:
                        bad = True
                    if c.contents or getattr(c, "cache_id", None):
                        good = True
                elif ref.startswith("clue.") and ref not in self.clues:
                    good = True
            if self.ground.get(dest.id):
                good = True
            # Check prisoners or quest objectives at destination
            if dest.id == "loc.m5" and any(v == "captive" for v in self.prisoners.values()):
                good = True
            if dest.id in {"loc.wheel_pit", "loc.m7"} and not self.quest_rewarded:
                good = True
            if self._blocked(next((ex.blocked_by for ex in loc.exits if ex.to == target_id), None)):
                bad = True
        elif target_kind == "container":
            container = self.ir.container(target_id)
            label = f"Open {target_id.replace('container.', '').replace('_', ' ').title()}"
            trapped = bool(
                (container.trap_damage and container.id not in self.equipment_state["traps"])
                or (
                    container.trap_spec is not None
                    and self._typed_trap_state(container.trap_spec.id)["status"] == "armed"
                )
            )
            if trapped or container.noise_encounters:
                bad = True
            if container.contents or getattr(container, "cache_id", None):
                good = True
        elif target_kind == "obstacle":
            label = f"Tackle {target_id.replace('obstacle.', '').replace('_', ' ').title()}"
            good = True
            if target_id in {"obstacle.roof_gap", "obstacle.sluice"}:
                bad = True
        elif target_kind == "rest":
            label = f"Rest here in {loc.name}"
            enc = self.ir.encounter_at(loc.id)
            if enc and enc.id not in self.cleared_encounters:
                bad = True
            if self.clock_started and self.clock_elapsed >= 10:
                bad = True
            injured = any(hp < mx for hp, mx in self.party_hp.values())
            spent_slots = any(
                u.spell_slots_1 < u.spell_slots_1_max or u.spell_slots_2 < u.spell_slots_2_max
                for u in self._resource_units().values()
            )
            if injured or spent_slots:
                good = True
        else:
            raise ValueError("Choose a valid course of action for Augury.")

        if good and bad:
            return label, "Weal and woe", "both good and bad results"
        if good:
            return label, "Weal", "good results"
        if bad:
            return label, "Woe", "bad results"
        return label, "Indifference", "neither good nor bad results"

    def _w4_locate_object_scan(self: WorldSession, category: str) -> str:
        """Locate Object (SRD 5.2 p. 145): nearest matching uncollected object within 1,000 ft; lead blocks."""
        cat_label = dict(_LOCATE_OBJECT_CATEGORIES).get(category)
        if not cat_label:
            raise ValueError("Choose a valid object category for Locate Object.")

        paths = _bfs_paths(self.ir, self.location_id)
        item_by_id = {i.id: i for i in self.ir.items}
        candidates: list[tuple[int, str, str, list[str]]] = []

        for loc in self.ir.locations:
            if loc.id not in paths:
                continue
            path = paths[loc.id]
            hops = len(path)

            # 1) Ground items
            for item_id in sorted(self.ground.get(loc.id, set())):
                it = item_by_id.get(item_id)
                name = self.item_names.get(item_id, it.name if it else item_id)
                itype = self.item_types.get(item_id, it.type if it else "")
                if _item_category_matches(item_id, name, itype, it.srd_ref if it else None, category):
                    candidates.append((hops, loc.id, name, path))

            # 2) Items inside unopened containers — BLOCKED by any thickness of lead (SRD p. 145)
            for ref in loc.contains:
                if not ref.startswith("container.") or ref in self.opened:
                    continue
                container = self.ir.container(ref)
                if _container_is_lead_lined(container):
                    continue  # SRD 5.2 p. 145: any thickness of lead blocks Locate Object completely!
                for item_id in container.contents:
                    if not item_id.startswith("item."):
                        continue
                    it = item_by_id.get(item_id)
                    name = self.item_names.get(item_id, it.name if it else item_id)
                    itype = self.item_types.get(item_id, it.type if it else "")
                    if _item_category_matches(item_id, name, itype, it.srd_ref if it else None, category):
                        candidates.append((hops, loc.id, name, path))

            # 3) Notable magic/key items carried by uncleared encounter foes (e.g. Vale's Wand/Potion)
            enc = self.ir.encounter_at(loc.id)
            if enc and enc.id not in self.cleared_encounters:
                if enc.id == "encounter.vale" and category == "magic_items":
                    candidates.append((hops, loc.id, "Wand of Magic Missiles", path))
                elif enc.id == "encounter.kessel" and category == "treasure":
                    candidates.append((hops, loc.id, "Sluice Foreman's Seal", path))

        if not candidates:
            return (
                f"No unobstructed object matching '{cat_label}' is sensed within 1,000 feet "
                "(any thickness of lead blocks this spell)."
            )

        candidates.sort(key=lambda row: (row[0], row[1], row[2]))
        hops, dest_id, obj_name, path = candidates[0]
        dest_label = self._w4_location_label(dest_id)
        if hops == 0:
            return f"You sense a strong pull right here in {dest_label} toward {obj_name}."
        first_step = self._w4_location_label(path[0])
        approx_ft = hops * 35
        if hops == 1 or dest_id not in self.visited_locations:
            return (
                f"You sense a pull toward {obj_name} (~{approx_ft} ft away, within 1,000 ft): "
                f"direction leads toward {first_step}."
            )
        return (
            f"You sense a pull toward {obj_name} (~{approx_ft} ft away, within 1,000 ft): "
            f"head via {first_step} toward {dest_label}."
        )

    def _w4_locate_nature_scan(self: WorldSession, kind_key: str) -> str:
        """Locate Animals or Plants (SRD 5.2 p. 144): direction & distance within 5 miles."""
        kind_label = dict(_LOCATE_NATURE_KINDS).get(kind_key)
        if not kind_label:
            raise ValueError("Choose a valid Beast or Plant kind.")

        if kind_key == "wild_plants":
            if self._is_mill():
                return (
                    "Within 5 miles: dense wet river sedge, willowherb, and damp stone moss grow "
                    "about 40 feet away along the sluice bank and outer millrace."
                )
            if self.ir.adventure.id == "hollowbeck":
                return (
                    "Within 5 miles: wild hill-thyme, graveyard yew, and damp wall moss grow "
                    "about 60 feet away along the Cemetery Grounds and village hillside."
                )
            return "Within 5 miles: hardy mosses and wild grasses grow within 100 feet outside."

        if kind_key == "plant_creatures":
            return "No Plant creatures are sensed within 5 miles."

        paths = _bfs_paths(self.ir, self.location_id)
        matches: list[tuple[int, str, str, list[str]]] = []
        for enc in self.ir.encounters:
            if enc.id in self.cleared_encounters:
                continue
            beast_info = _ENCOUNTER_BEAST_KINDS.get(enc.id)
            if not beast_info:
                continue
            bkind, blabel = beast_info
            if kind_key in {"any_beast", bkind} and enc.location in paths:
                path = paths[enc.location]
                matches.append((len(path), enc.location, blabel, path))

        if not matches:
            return f"No living '{kind_label}' are sensed within the immediate area (5-mile range)."

        matches.sort(key=lambda row: (row[0], row[1]))
        hops, dest_id, blabel, path = matches[0]
        dest_label = self._w4_location_label(dest_id)
        if hops == 0:
            return f"Closest {blabel}: right here in {dest_label} (within 30 feet)."
        first_step = self._w4_location_label(path[0])
        approx_ft = hops * 40
        if hops == 1 or dest_id not in self.visited_locations:
            return (
                f"Closest {blabel}: approximately {approx_ft} feet away — "
                f"direction leads toward {first_step}."
            )
        return (
            f"Closest {blabel}: approximately {approx_ft} feet away — "
            f"direction leads via {first_step} toward {dest_label}."
        )
