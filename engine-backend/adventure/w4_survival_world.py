"""Exploration consumers & two-step prompts for W4 Batch B (7 survival/rest/light/logistics spells).

Canonical rules: Spell Descriptions (Continual Flame p. 119, Create or Destroy
Water p. 121, Floating Disk p. 133, Gentle Repose p. 135, Mending p. 148,
Purify Food and Drink p. 157, Rope Trick p. 159), Spellcasting → Rituals
(p. 104), and Wizard → Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf; attribution
in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from models import WorldActionView, WorldPromptView
from srd.status import remove_status, sync_status
from srd.w4_divination import ONE_MINUTE_ROUNDS
from srd.w4_survival import (
    CONTINUAL_FLAME_COST_GP,
    FLOATING_DISK_CAPACITY_LB,
    GENTLE_REPOSE_COST_CP,
    ONE_HOUR_ROUNDS,
    TEN_DAYS_ROUNDS,
    is_continual_flame_active,
    is_continual_flame_covered,
    is_floating_disk_active,
    is_gentle_repose_active,
)
from srd.w4_utility import (
    RITUAL_EXTRA_ROUNDS,
    can_cast_ritual,
    unit_ability_ids_readonly as granted_ability_ids_for,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _apply_survival_status(
    caster,
    target,
    spell: str,
    conditions: list[str],
    *,
    rounds: int,
    slot: int = 0,
    permanent: bool = False,
    covered: bool = False,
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
    }
    if permanent:
        entry["permanent"] = True
    if spell == "continual_flame":
        entry["covered"] = covered
    target.status_sources.append(entry)
    sync_status(target)


class W4SurvivalWorld:
    # ------------------------------------------------------------------
    # Consumed currency helpers (accepted B1 contract)
    # ------------------------------------------------------------------

    def _w4_continual_flame_cost(self: WorldSession) -> tuple[int, str]:
        """Return (cost_in_world_currency_units, human_label) for 50 gp ruby dust."""
        if self._is_mill():
            return CONTINUAL_FLAME_COST_GP * 10, f"{CONTINUAL_FLAME_COST_GP * 10} sp ({CONTINUAL_FLAME_COST_GP} gp)"
        return CONTINUAL_FLAME_COST_GP, f"{CONTINUAL_FLAME_COST_GP} gp"

    def _w4_continual_flame_afford(self: WorldSession) -> tuple[bool, str | None, str]:
        cost, label = self._w4_continual_flame_cost()
        if self.currency >= cost:
            return True, None, label
        return False, f"Requires ruby dust worth {label} (consumed by the spell).", label

    def _w4_spend_continual_flame_cost(self: WorldSession) -> str:
        ok, reason, label = self._w4_continual_flame_afford()
        if not ok:
            raise ValueError(reason or "Not enough funds for Continual Flame's ruby dust.")
        cost, _ = self._w4_continual_flame_cost()
        self.currency -= cost
        return label

    def _w4_spend_gentle_repose_cp(self: WorldSession) -> str:
        """Deduct 2 cp from purse when available; pocket change covers 0 cp (B1)."""
        unit_cp = 10 if self._is_mill() else 100
        total_cp = max(0, self.currency * unit_cp + self.currency_remainder_cp)
        if total_cp >= GENTLE_REPOSE_COST_CP:
            new_total = total_cp - GENTLE_REPOSE_COST_CP
            self.currency, self.currency_remainder_cp = divmod(new_total, unit_cp)
            return "2 cp consumed"
        return "2 cp from pocket change consumed"

    # ------------------------------------------------------------------
    # Rope Trick & Floating Disk state helpers (accepted B2 & B4 contracts)
    # ------------------------------------------------------------------

    def _w4_rope_trick_active_here(self: WorldSession) -> dict | None:
        """Return active Rope Trick pocket metadata if open in this cleared room."""
        rt = self.equipment_state.get("rope_trick")
        if not isinstance(rt, dict):
            return None
        if rt.get("location") != self.location_id:
            return None
        if int(rt.get("expires_round", 0)) <= self.elapsed_rounds:
            self._w4_clear_rope_trick()
            return None
        enc = self.ir.encounter_at(self.location_id)
        if enc is not None and enc.id not in self.cleared_encounters:
            return None
        return rt

    def _w4_clear_rope_trick(self: WorldSession) -> None:
        self.equipment_state.pop("rope_trick", None)
        for u in self._resource_units().values():
            if "rope_trick" in u.conditions or any(e.get("spell") == "rope_trick" for e in u.status_sources):
                remove_status(u, spell="rope_trick")
                u.conditions = [c for c in u.conditions if c != "rope_trick"]

    def _w4_floating_disk_capacity_lb(self: WorldSession) -> float:
        """Total extra cargo capacity (500 lb per active Floating Disk on a conscious caster)."""
        total = 0.0
        units = self._resource_units()
        for slot in self.party_slots:
            u = units.get(slot.id)
            if u is None or u.dead or u.hp <= 0:
                continue
            if is_floating_disk_active(u):
                total += FLOATING_DISK_CAPACITY_LB
        return total

    def _w4_tick_survival_effects(self: WorldSession, rounds: int) -> None:
        """O(1) decrement for 10-day Gentle Repose and expiry cleanup for Rope Trick."""
        if rounds <= 0:
            return
        # 1) O(1) decrement of Gentle Repose on dead party members (avoids 144k-round loop)
        for unit in self._resource_units().values():
            changed = False
            kept = []
            for eff in unit.status_sources:
                if eff.get("spell") == "gentle_repose":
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
                self._note_learned(f"Gentle Repose expires on {unit.name}'s remains.")
        # 2) Expire room remains timestamps after elapsed_rounds is updated
        remains = self.equipment_state.get("gentle_repose_remains")
        if isinstance(remains, dict):
            expired_keys = [
                k for k, exp in remains.items()
                if isinstance(exp, (int, float)) and exp <= self.elapsed_rounds + rounds
            ]
            for k in expired_keys:
                remains.pop(k, None)
        # 3) Expire Rope Trick if its 1-hour duration has elapsed
        rt = self.equipment_state.get("rope_trick")
        if isinstance(rt, dict) and int(rt.get("expires_round", 0)) <= self.elapsed_rounds + rounds:
            self._w4_clear_rope_trick()

    # ------------------------------------------------------------------
    # Target discovery helpers (Mending & Gentle Repose)
    # ------------------------------------------------------------------

    def _w4_damaged_containers_here(self: WorldSession) -> list[tuple[str, str, int, int]]:
        """Damaged containers at this location: [(id, label, cur_hp, max_hp)]."""
        loc = self._location()
        dur = self.equipment_state.get("durability", {})
        found: list[tuple[str, str, int, int]] = []
        for ref in loc.contains:
            if not ref.startswith("container."):
                continue
            container = self.ir.container(ref)
            if container.object_hp <= 0:
                continue
            cur = dur.get(container.id)
            if cur is not None and cur < container.object_hp:
                label = container.id.replace("container.", "").replace("_", " ").title()
                found.append((container.id, label, int(cur), int(container.object_hp)))
        return found

    def _w4_broken_objects_here(self: WorldSession) -> list[tuple[str, str]]:
        """Reusable exploration hook for authored broken/torn objects at this location."""
        raw = self.equipment_state.get("broken_objects", {})
        if not isinstance(raw, dict):
            return []
        here = raw.get(self.location_id)
        if not isinstance(here, dict):
            return []
        return [
            (str(obj_id), str(label))
            for obj_id, label in sorted(here.items())
            if label
        ]

    def _w4_gentle_repose_targets_here(self: WorldSession) -> list[tuple[str, str]]:
        """Return unprotected corpses/remains at this location: [(target_key, label)]."""
        targets: list[tuple[str, str]] = []
        remains = self.equipment_state.get("gentle_repose_remains", {})
        if not isinstance(remains, dict):
            remains = {}

        # 1) Dead party members
        units = self._resource_units()
        for slot in self.party_slots:
            u = units.get(slot.id)
            if u is not None and u.dead and not is_gentle_repose_active(u):
                targets.append((f"unit:{u.id}", f"{u.name}'s fallen remains"))

        # 2) Cleared encounter remains at this location (living/corpse encounters)
        enc = self.ir.encounter_at(self.location_id)
        if enc is not None and enc.id in self.cleared_encounters:
            # Skip purely incorporeal encounters (e.g. Specter leaves no physical corpse)
            if enc.id != "encounter.specter":
                key = f"encounter:{enc.id}"
                if int(remains.get(key, 0)) <= self.elapsed_rounds:
                    loc_name = self._location().name
                    targets.append((key, f"Fallen remains in {loc_name}"))

        # 3) Authored burial remains in Hollowbeck Cemetery / Crypt
        loc_id = self.location_id
        if loc_id in {"loc.desecrated_row", "loc.crypt"}:
            key = f"graves:{loc_id}"
            if int(remains.get(key, 0)) <= self.elapsed_rounds:
                label = (
                    "Disturbed graves along Desecrated Row"
                    if loc_id == "loc.desecrated_row"
                    else "Interred remains in the Crypt"
                )
                targets.append((key, label))

        return targets

    # ------------------------------------------------------------------
    # Drawer action builders (Light drawer + Utility drawer)
    # ------------------------------------------------------------------

    def _w4_batch_b_light_actions(self: WorldSession) -> list[WorldActionView]:
        """Continual Flame (cast + Cover/Uncover) inside 'Light and supplies' drawer."""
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
            if is_continual_flame_active(caster):
                if is_continual_flame_covered(caster):
                    rows.append(
                        WorldActionView(
                            id=f"spell-continual-flame:uncover:{caster.id}",
                            label=f"Uncover Continual Flame ({caster.name}, 20/20 ft eternal light)",
                            verb="light",
                            enabled=caster.hp > 0 and not caster.dead,
                            reason=None if caster.hp > 0 and not caster.dead else "A conscious bearer is required.",
                        )
                    )
                else:
                    rows.append(
                        WorldActionView(
                            id=f"spell-continual-flame:cover:{caster.id}",
                            label=f"Cover Continual Flame ({caster.name}, hide eternal flame)",
                            verb="light",
                            enabled=caster.hp > 0 and not caster.dead,
                            reason=None if caster.hp > 0 and not caster.dead else "A conscious bearer is required.",
                        )
                    )
            elif "continual_flame" in granted:
                ok_slot, slot_reason, cost_label = self._w4_slot_status(caster, "continual_flame", 2)
                gold_ok, gold_reason, gold_label = self._w4_continual_flame_afford()
                rows.append(
                    WorldActionView(
                        id=f"spell-continual-flame:cast:{caster.id}",
                        label=(
                            f"Cast Continual Flame ({caster.name}, {cost_label}, "
                            f"{gold_label}, eternal light)"
                        ),
                        verb="light",
                        enabled=eligible and ok_slot and gold_ok,
                        reason=elig_reason or gold_reason or slot_reason,
                    )
                )
        return rows

    def _w4_batch_b_drawer_actions(self: WorldSession) -> list[WorldActionView]:
        """Batch B utility spells in the 'Utility spells' exploration drawer."""
        if self.mode != "explore" or self.dialogue_node:
            return []
        rows: list[WorldActionView] = []
        units = self._resource_units()
        from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor

        repose_targets = self._w4_gentle_repose_targets_here()
        rt_active = self._w4_rope_trick_active_here()
        enc_here = self.ir.encounter_at(self.location_id)
        uncleared_here = enc_here is not None and enc_here.id not in self.cleared_encounters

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

            # 1. Mending (Cantrip, 1 min)
            if "mending" in granted:
                damaged_cnt = len(self._w4_damaged_containers_here()) + len(self._w4_broken_objects_here())
                suffix = f" — {damaged_cnt} damaged object(s) here" if damaged_cnt else ""
                rows.append(
                    WorldActionView(
                        id=f"spell-mending:cast:{caster.id}",
                        label=f"Cast Mending ({caster.name}, 1 min, Cantrip){suffix}",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 2. Create or Destroy Water (Cleric/Druid L1, Action — two-step prompt)
            if "create_or_destroy_water" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "create_or_destroy_water", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-water:prompt:{caster.id}",
                        label=f"Create or Destroy Water… ({caster.name}, {cost_label})",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )

            # 3. Purify Food and Drink (Cleric/Druid/Paladin L1, Action or 10-min Ritual)
            if "purify_food_and_drink" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "purify_food_and_drink", 1)
                rows.append(
                    WorldActionView(
                        id=f"spell-purify-food:slot:{caster.id}",
                        label=f"Cast Purify Food and Drink ({caster.name}, {cost_label})",
                        verb="utility_spell",
                        enabled=eligible and ok,
                        reason=elig_reason or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "purify_food_and_drink", slot.record):
                rows.append(
                    WorldActionView(
                        id=f"spell-purify-food:ritual:{caster.id}",
                        label=f"Ritual: Purify Food and Drink ({caster.name}, 10 min, no slot)",
                        verb="utility_spell",
                        enabled=eligible,
                        reason=elig_reason,
                    )
                )

            # 4. Floating Disk (Wizard L1, Action or 10-min Ritual / Ritual Adept, 1 hr, +500 lb)
            if is_floating_disk_active(caster):
                rem_rounds = caster.timed_conditions.get("floating_disk", 0)
                mins = max(1, (rem_rounds + 9) // 10)
                rows.append(
                    WorldActionView(
                        id=f"spell-floating-disk:dismiss:{caster.id}",
                        label=f"Dismiss Floating Disk ({caster.name}, +500 lb cargo, {mins} min left)",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            else:
                if "floating_disk" in granted:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "floating_disk", 1)
                    rows.append(
                        WorldActionView(
                            id=f"spell-floating-disk:slot:{caster.id}",
                            label=f"Cast Floating Disk ({caster.name}, {cost_label}, 1 hr, +500 lb cargo)",
                            verb="utility_spell",
                            enabled=eligible and ok,
                            reason=elig_reason or slot_reason,
                        )
                    )
                if can_cast_ritual(caster, "floating_disk", slot.record):
                    prefix = "Ritual" if "floating_disk" in granted else "Ritual Adept"
                    rows.append(
                        WorldActionView(
                            id=f"spell-floating-disk:ritual:{caster.id}",
                            label=f"{prefix}: Floating Disk ({caster.name}, 10 min, 1 hr, +500 lb, no slot)",
                            verb="utility_spell",
                            enabled=eligible,
                            reason=elig_reason,
                        )
                    )

            # 5. Gentle Repose (Cleric/Paladin/Wizard L2, Action or 10-min Ritual / Ritual Adept, 2 cp)
            no_corpse_reason = None if repose_targets else "No unprotected corpses or remains here."
            if "gentle_repose" in granted:
                ok, slot_reason, cost_label = self._w4_slot_status(caster, "gentle_repose", 2)
                rows.append(
                    WorldActionView(
                        id=f"spell-gentle-repose:slot:{caster.id}",
                        label=f"Cast Gentle Repose ({caster.name}, {cost_label}, 10 days, 2 cp)",
                        verb="utility_spell",
                        enabled=eligible and ok and bool(repose_targets),
                        reason=elig_reason or no_corpse_reason or slot_reason,
                    )
                )
            if can_cast_ritual(caster, "gentle_repose", slot.record):
                prefix = "Ritual" if "gentle_repose" in granted else "Ritual Adept"
                rows.append(
                    WorldActionView(
                        id=f"spell-gentle-repose:ritual:{caster.id}",
                        label=f"{prefix}: Gentle Repose ({caster.name}, 10 min, 10 days, 2 cp, no slot)",
                        verb="utility_spell",
                        enabled=eligible and bool(repose_targets),
                        reason=elig_reason or no_corpse_reason,
                    )
                )

            # 6. Rope Trick (Wizard L2, Action, 1 hr extradimensional shelter)
            if "rope_trick" in granted:
                if rt_active is not None:
                    mins = max(1, (int(rt_active["expires_round"]) - self.elapsed_rounds + 9) // 10)
                    rows.append(
                        WorldActionView(
                            id=f"spell-rope-trick:status:{caster.id}",
                            label=f"Rope Trick shelter open overhead ({mins} min left — Short Rest available)",
                            verb="utility_spell",
                            enabled=False,
                            reason="Use 'Short rest inside Rope Trick (1 hour)' in Rest controls.",
                        )
                    )
                else:
                    ok, slot_reason, cost_label = self._w4_slot_status(caster, "rope_trick", 2)
                    rt_reason = (
                        elig_reason
                        or ("Clear threats in this room before opening a Rope Trick shelter." if uncleared_here else None)
                        or slot_reason
                    )
                    rows.append(
                        WorldActionView(
                            id=f"spell-rope-trick:cast:{caster.id}",
                            label=f"Cast Rope Trick ({caster.name}, {cost_label}, 1 hr safe Short Rest)",
                            verb="utility_spell",
                            enabled=rt_reason is None,
                            reason=rt_reason,
                        )
                    )

        return rows

    # ------------------------------------------------------------------
    # Two-step prompt view for Batch B (Mending / Water / Gentle Repose)
    # ------------------------------------------------------------------

    def _w4_batch_b_prompt_view(self: WorldSession) -> WorldPromptView | None:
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

        if kind == "create_or_destroy_water":
            from srd.c5_slots import available_ranks

            ranks = available_ranks(caster, 1, ability_id="create_or_destroy_water")
            rank = ranks[0] if ranks else 1
            gal = 10 * rank
            cube_ft = 30 + 5 * (rank - 1)
            options = [
                WorldActionView(
                    id=f"spell-water-pick:{uid}:create_containers",
                    label=f"Create Water — Fill containers ({gal} gallons of clean water)",
                    verb="utility_prompt",
                    enabled=True,
                ),
                WorldActionView(
                    id=f"spell-water-pick:{uid}:create_rain",
                    label=f"Create Water — Rain ({cube_ft}-ft Cube, extinguishes exposed flames)",
                    verb="utility_prompt",
                    enabled=True,
                ),
                WorldActionView(
                    id=f"spell-water-pick:{uid}:destroy_containers",
                    label=f"Destroy Water — Drain open containers ({gal} gallons)",
                    verb="utility_prompt",
                    enabled=True,
                ),
                WorldActionView(
                    id=f"spell-water-pick:{uid}:destroy_fog",
                    label=f"Destroy Water — Clear fog ({cube_ft}-ft Cube)",
                    verb="utility_prompt",
                    enabled=True,
                ),
            ]
            return WorldPromptView(
                id=f"create_or_destroy_water:slot:{uid}",
                title=f"Create or Destroy Water — {caster.name}",
                description=(
                    f"Choose an effect (L{rank} slot, 30 ft range). Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "mending":
            options: list[WorldActionView] = []
            for cid, clabel, cur_hp, max_hp in self._w4_damaged_containers_here():
                options.append(
                    WorldActionView(
                        id=f"spell-mending-pick:{uid}:container:{cid}",
                        label=f"Repair {clabel} (durability {cur_hp}/{max_hp} → {max_hp}/{max_hp})",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            for oid, olabel in self._w4_broken_objects_here():
                options.append(
                    WorldActionView(
                        id=f"spell-mending-pick:{uid}:object:{oid}",
                        label=f"Mend {olabel}",
                        verb="utility_prompt",
                        enabled=True,
                    )
                )
            options.append(
                WorldActionView(
                    id=f"spell-mending-pick:{uid}:gear:party",
                    label="Mend worn straps, cloaks, and mundane party gear",
                    verb="utility_prompt",
                    enabled=True,
                )
            )
            return WorldPromptView(
                id=f"mending:cantrip:{uid}",
                title=f"Mending — {caster.name}",
                description=(
                    "Choose a broken object (≤1 ft break or tear) to repair in 1 minute (Cantrip). "
                    "Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        if kind == "gentle_repose":
            targets = self._w4_gentle_repose_targets_here()
            if not targets:
                self._utility_prompt = None
                return None
            cost_desc = "10-min Ritual, 2 cp, no slot" if mode == "ritual" else "L2 slot, 2 cp"
            options = [
                WorldActionView(
                    id=f"spell-gentle-repose-pick:{mode}:{uid}:{tkey}",
                    label=f"Preserve {tlabel} (10 days)",
                    verb="utility_prompt",
                    enabled=True,
                )
                for tkey, tlabel in targets
            ]
            return WorldPromptView(
                id=f"gentle_repose:{mode}:{uid}",
                title=f"Gentle Repose — {caster.name}",
                description=(
                    f"Choose remains to protect from decay and becoming Undead for 10 days ({cost_desc}). "
                    "Cancel spends nothing."
                ),
                options=options,
                cancel_action_id="spell-prompt:cancel",
            )

        return None

    # ------------------------------------------------------------------
    # Action dispatcher for Batch B
    # ------------------------------------------------------------------

    def _w4_batch_b_action(self: WorldSession, action_id: str) -> bool:
        """Handle Batch B exploration actions. Returns True if handled."""
        units = self._resource_units()

        # 1. Continual Flame (cast / cover / uncover)
        if action_id.startswith("spell-continual-flame:"):
            _, op, uid = action_id.split(":", 2)
            caster = units.get(uid)
            if caster is None or caster.dead or caster.hp <= 0:
                raise ValueError("A conscious hero is required.")
            if op == "cover":
                if not is_continual_flame_active(caster):
                    raise ValueError(f"{caster.name} does not carry an active Continual Flame.")
                slot_rank = next(
                    (e.get("slot", 2) for e in caster.status_sources if e.get("spell") == "continual_flame"),
                    2,
                )
                _apply_survival_status(
                    caster,
                    caster,
                    "continual_flame",
                    ["continual_flame_covered"],
                    rounds=0,
                    slot=slot_rank,
                    permanent=True,
                    covered=True,
                )
                self._note_learned(
                    f"{caster.name} covers the Continual Flame, hiding its light without extinguishing it."
                )
                return True
            if op == "uncover":
                if not is_continual_flame_active(caster):
                    raise ValueError(f"{caster.name} does not carry an active Continual Flame.")
                slot_rank = next(
                    (e.get("slot", 2) for e in caster.status_sources if e.get("spell") == "continual_flame"),
                    2,
                )
                _apply_survival_status(
                    caster,
                    caster,
                    "continual_flame",
                    ["continual_flame"],
                    rounds=0,
                    slot=slot_rank,
                    permanent=True,
                    covered=False,
                )
                self._note_learned(
                    f"{caster.name} uncovers the Continual Flame — Bright Light 20 ft and Dim Light 20 ft farther."
                )
                return True
            if op != "cast":
                raise ValueError("Invalid Continual Flame action.")
            if not self._w4_caster_eligible(caster) or "continual_flame" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Continual Flame right now.")
            ok_gold, gold_reason, _ = self._w4_continual_flame_afford()
            if not ok_gold:
                raise ValueError(gold_reason or "Not enough funds for Continual Flame's ruby dust.")
            cost_note = self._w4_spend_slot_or_free(caster, "continual_flame", 2)
            gold_note = self._w4_spend_continual_flame_cost()
            slot_rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 2
            self._elapse(1)
            _apply_survival_status(
                caster,
                caster,
                "continual_flame",
                ["continual_flame"],
                rounds=0,
                slot=slot_rank,
                permanent=True,
                covered=False,
            )
            self._note_learned(
                f"{caster.name} casts Continual Flame ({cost_note}, {gold_note} ruby dust consumed): "
                "an eternal, heatless flame springs to life (Bright Light 20 ft, Dim Light 20 ft farther, "
                "hands free, Until dispelled; can be covered or uncovered at will)."
            )
            return True

        # 2. Mending (Cantrip, 1 min)
        if action_id.startswith("spell-mending:cast:"):
            uid = action_id.removeprefix("spell-mending:cast:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "mending" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Mending right now.")
            if self._w4_damaged_containers_here() or self._w4_broken_objects_here():
                self._utility_prompt = {"kind": "mending", "caster_id": uid, "mode": "cantrip"}
                return True
            self._elapse(ONE_MINUTE_ROUNDS)
            if self.quest_failed:
                self._note_learned("Time runs out before Mending completes.")
                return True
            self._note_learned(
                f"{caster.name} spends 1 minute casting Mending on worn straps, cloaks, and mundane gear, "
                "leaving no trace of wear (Mending repairs physical breaks ≤1 ft and cannot restore magic)."
            )
            return True

        if action_id.startswith("spell-mending-pick:"):
            _, uid, target_kind, target_id = action_id.split(":", 3)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "mending" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Mending right now.")
            self._utility_prompt = None
            self._elapse(ONE_MINUTE_ROUNDS)
            if self.quest_failed:
                self._note_learned("Time runs out before Mending completes.")
                return True
            if target_kind == "container":
                container = self.ir.container(target_id)
                self.equipment_state["durability"][container.id] = container.object_hp
                clabel = container.id.replace("container.", "").replace("_", " ").title()
                self._note_learned(
                    f"{caster.name} casts Mending (1 min) on {clabel}: physical splits and cracked fittings "
                    f"knit seamlessly back together (durability restored to {container.object_hp}/{container.object_hp})."
                )
                return True
            if target_kind == "object":
                broken = self.equipment_state.get("broken_objects", {}).get(self.location_id, {})
                label = broken.pop(target_id, target_id) if isinstance(broken, dict) else target_id
                mended = self.equipment_state.setdefault("mended_objects", {})
                mended[f"{self.location_id}:{target_id}"] = True
                self._note_learned(
                    f"{caster.name} casts Mending (1 min) on {label}: the break fuses seamlessly without a trace."
                )
                return True
            self._note_learned(
                f"{caster.name} casts Mending (1 min) on worn party gear, repairing minor tears and cracked fittings."
            )
            return True

        # 3. Create or Destroy Water (two-step prompt)
        if action_id.startswith("spell-water:prompt:"):
            uid = action_id.removeprefix("spell-water:prompt:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "create_or_destroy_water" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Create or Destroy Water right now.")
            ok, reason, _ = self._w4_slot_status(caster, "create_or_destroy_water", 1)
            if not ok:
                raise ValueError(reason or "No spell slot remaining.")
            self._utility_prompt = {"kind": "create_or_destroy_water", "caster_id": uid, "mode": "slot"}
            return True

        if action_id.startswith("spell-water-pick:"):
            _, uid, choice = action_id.split(":", 2)
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "create_or_destroy_water" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Create or Destroy Water right now.")
            self._utility_prompt = None
            cost_note = self._w4_spend_slot_or_free(caster, "create_or_destroy_water", 1)
            rank = int(cost_note[1]) if cost_note.startswith("L") and cost_note[1:2].isdigit() else 1
            gal = 10 * rank
            cube_ft = 30 + 5 * (rank - 1)
            self._elapse(1)
            loc = self._location()
            if choice == "create_containers":
                self.equipment_state["water_gallons"] = int(self.equipment_state.get("water_gallons", 0)) + gal
                self._note_learned(
                    f"{caster.name} casts Create or Destroy Water ({cost_note} — Create Water): "
                    f"{gal} gallons of clean drinking water fill the party's waterskins and open vessels."
                )
                return True
            if choice == "create_rain":
                snuffed: list[str] = []
                for slot in self.party_slots:
                    rec = slot.record
                    if rec and rec.light_state.get("lit") == "torch":
                        rec.light_state.pop("lit", None)
                        snuffed.append(f"{slot.name}'s Torch")
                if loc.kindling_fire:
                    ext = self.equipment_state.setdefault("extinguished_fires", [])
                    if loc.id not in ext:
                        ext.append(loc.id)
                    snuffed.append(f"the hearth fire in {loc.name}")
                if snuffed:
                    self._sync_lights(refresh_stats=True)
                    what = ", ".join(snuffed)
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Create Water rain, "
                        f"{cube_ft}-ft Cube): rain falls and extinguishes {what} "
                        "(magical Continual Flame is unaffected)."
                    )
                else:
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Create Water rain, "
                        f"{cube_ft}-ft Cube): cool rain splashes down across {loc.name}, finding no exposed "
                        "nonmagical flames to quench (Continual Flame cannot be quenched)."
                    )
                return True
            if choice == "destroy_containers":
                depth = self._water_depth(loc)
                if depth != "none":
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Destroy Water): "
                        f"up to {gal} gallons vanish from open vessels, though the spell cannot drain "
                        f"the {depth}-deep flooding filling {loc.name}."
                    )
                else:
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Destroy Water): "
                        f"up to {gal} gallons of standing water evaporate cleanly into dry air."
                    )
                return True
            if choice == "destroy_fog":
                fog_rooms = self.equipment_state.get("fog_locations", [])
                if isinstance(fog_rooms, list) and loc.id in fog_rooms:
                    fog_rooms.remove(loc.id)
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Destroy Water, "
                        f"{cube_ft}-ft Cube): the fog blanketing {loc.name} dissipates instantly."
                    )
                else:
                    self._note_learned(
                        f"{caster.name} casts Create or Destroy Water ({cost_note} — Destroy Water, "
                        f"{cube_ft}-ft Cube): dry air sweeps through {loc.name}; no fog hangs here to disperse."
                    )
                return True
            raise ValueError("Invalid Create or Destroy Water choice.")

        # 4. Purify Food and Drink (slot or 10-min Ritual)
        if action_id.startswith("spell-purify-food:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Purify Food and Drink right now.")
            if mode == "slot":
                if "purify_food_and_drink" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Purify Food and Drink prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "purify_food_and_drink", 1)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "purify_food_and_drink", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Purify Food and Drink as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Purify Food and Drink mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Purify Food and Drink completes.")
                return True
            tainted = self.equipment_state.get("tainted_food", {})
            loc_id = self.location_id
            cleared_note = None
            if isinstance(tainted, dict) and loc_id in tainted:
                cleared_note = str(tainted.pop(loc_id))
            if cleared_note:
                self._note_learned(
                    f"{caster.name} casts Purify Food and Drink ({cost_note}): poison and rot vanish "
                    f"from {cleared_note} within 5 feet (nonmagical food and drink only)."
                )
            else:
                self._note_learned(
                    f"{caster.name} casts Purify Food and Drink ({cost_note}): the party's rations "
                    "and waterskins within 5 feet are cleansed of any rot or poison and confirmed safe "
                    "(magical potions are unaffected)."
                )
            return True

        # 5. Floating Disk (slot, 10-min Ritual / Ritual Adept, or dismiss)
        if action_id.startswith("spell-floating-disk:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if mode == "dismiss":
                if caster is None or not is_floating_disk_active(caster):
                    raise ValueError("No active Floating Disk to dismiss.")
                caster.timed_conditions.pop("floating_disk", None)
                remove_status(caster, spell="floating_disk")
                caster.conditions = [c for c in caster.conditions if c != "floating_disk"]
                overload = " The party is now overloaded." if self._overloaded() else ""
                self._note_learned(
                    f"{caster.name} dismisses Floating Disk; its cargo settles to the ground.{overload}"
                )
                return True
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Floating Disk right now.")
            if mode == "slot":
                if "floating_disk" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Floating Disk prepared.")
                cost_note = self._w4_spend_slot_or_free(caster, "floating_disk", 1)
                elapsed = 1
            elif mode == "ritual":
                if not can_cast_ritual(caster, "floating_disk", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Floating Disk as a Ritual.")
                cost_note = "10-minute Ritual, no slot"
                elapsed = RITUAL_EXTRA_ROUNDS
            else:
                raise ValueError("Invalid Floating Disk mode.")
            self._elapse(elapsed)
            if self.quest_failed:
                self._note_learned("Time runs out before Floating Disk completes.")
                return True
            caster.timed_conditions["floating_disk"] = ONE_HOUR_ROUNDS
            if "floating_disk" not in caster.conditions:
                caster.conditions = sorted({*caster.conditions, "floating_disk"})
            self._note_learned(
                f"{caster.name} casts Floating Disk ({cost_note}): a 3-ft force disk hovers 3 feet "
                "above the floor for 1 hour, carrying up to 500 lb of shared party cargo and following within 20 ft."
            )
            return True

        # 6. Gentle Repose (slot or 10-min Ritual / Ritual Adept, 2 cp consumed)
        if action_id.startswith("spell-gentle-repose:"):
            _, mode, uid = action_id.split(":", 2)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Gentle Repose right now.")
            if mode == "slot":
                if "gentle_repose" not in granted_ability_ids_for(caster):
                    raise ValueError(f"{caster.name} does not have Gentle Repose prepared.")
                ok, reason, _ = self._w4_slot_status(caster, "gentle_repose", 2)
                if not ok:
                    raise ValueError(reason or "No level 2+ spell slot remaining.")
            elif mode == "ritual":
                if not can_cast_ritual(caster, "gentle_repose", slot.record if slot else None):
                    raise ValueError(f"{caster.name} cannot cast Gentle Repose as a Ritual.")
            else:
                raise ValueError("Invalid Gentle Repose mode.")
            targets = self._w4_gentle_repose_targets_here()
            if not targets:
                raise ValueError("No unprotected corpses or remains here.")
            if len(targets) > 1:
                self._utility_prompt = {"kind": "gentle_repose", "caster_id": uid, "mode": mode}
                return True
            return self._w4_resolve_gentle_repose(caster, slot, mode, targets[0][0], targets[0][1])

        if action_id.startswith("spell-gentle-repose-pick:"):
            _, mode, uid, tkey = action_id.split(":", 3)
            caster = units.get(uid)
            slot = next((s for s in self.party_slots if s.id == uid), None)
            if not self._w4_caster_eligible(caster):
                raise ValueError("That hero cannot cast Gentle Repose right now.")
            targets = dict(self._w4_gentle_repose_targets_here())
            if tkey not in targets:
                raise ValueError("Those remains are no longer available to target here.")
            self._utility_prompt = None
            return self._w4_resolve_gentle_repose(caster, slot, mode, tkey, targets[tkey])

        # 7. Rope Trick (Wizard L2, Action, 1 hr shelter enabling Short Rest in cleared rooms)
        if action_id.startswith("spell-rope-trick:cast:"):
            uid = action_id.removeprefix("spell-rope-trick:cast:")
            caster = units.get(uid)
            if not self._w4_caster_eligible(caster) or "rope_trick" not in granted_ability_ids_for(caster):
                raise ValueError("That hero cannot cast Rope Trick right now.")
            enc_here = self.ir.encounter_at(self.location_id)
            if enc_here is not None and enc_here.id not in self.cleared_encounters:
                raise ValueError("Clear threats in this room before opening a Rope Trick shelter.")
            cost_note = self._w4_spend_slot_or_free(caster, "rope_trick", 2)
            self._elapse(1)
            if self.quest_failed:
                self._note_learned("Time runs out before Rope Trick completes.")
                return True
            has_rope = any(
                s.record is not None and any(i.id == "rope" and i.qty > 0 for i in s.record.carried)
                for s in self.party_slots
            )
            rope_note = "using carried Rope" if has_rope else "using a short segment of rope from the component pouch"
            self.equipment_state["rope_trick"] = {
                "location": self.location_id,
                "caster_id": caster.id,
                "caster_name": caster.name,
                "expires_round": self.elapsed_rounds + ONE_HOUR_ROUNDS,
            }
            _apply_survival_status(
                caster,
                caster,
                "rope_trick",
                ["rope_trick"],
                rounds=ONE_HOUR_ROUNDS,
                slot=2,
            )
            self._note_learned(
                f"{caster.name} casts Rope Trick ({cost_note}, {rope_note}): the rope rises rigid into "
                "an Invisible 3-by-5-ft portal overhead lasting 1 hour (holds up to 8 Medium or smaller creatures). "
                "A safe 1-hour Short Rest is now available in this room."
            )
            return True

        return False

    def _w4_resolve_gentle_repose(
        self: WorldSession,
        caster,
        slot,
        mode: str,
        tkey: str,
        tlabel: str,
    ) -> bool:
        if mode == "slot":
            if "gentle_repose" not in granted_ability_ids_for(caster):
                raise ValueError(f"{caster.name} does not have Gentle Repose prepared.")
            cost_note = self._w4_spend_slot_or_free(caster, "gentle_repose", 2)
            elapsed = 1
        elif mode == "ritual":
            if not can_cast_ritual(caster, "gentle_repose", slot.record if slot else None):
                raise ValueError(f"{caster.name} cannot cast Gentle Repose as a Ritual.")
            cost_note = "10-minute Ritual, no slot"
            elapsed = RITUAL_EXTRA_ROUNDS
        else:
            raise ValueError("Invalid Gentle Repose mode.")
        cp_note = self._w4_spend_gentle_repose_cp()
        self._elapse(elapsed)
        if self.quest_failed:
            self._note_learned("Time runs out before Gentle Repose completes.")
            return True

        if tkey.startswith("unit:"):
            target_uid = tkey.removeprefix("unit:")
            target_unit = self._resource_units().get(target_uid)
            if target_unit is None or not target_unit.dead:
                raise ValueError("That fallen hero is no longer available to target.")
            _apply_survival_status(
                caster,
                target_unit,
                "gentle_repose",
                ["gentle_repose"],
                rounds=TEN_DAYS_ROUNDS,
                slot=2,
            )
        else:
            remains = self.equipment_state.setdefault("gentle_repose_remains", {})
            remains[tkey] = self.elapsed_rounds + TEN_DAYS_ROUNDS

        self._note_learned(
            f"{caster.name} casts Gentle Repose ({cost_note}, {cp_note}) on {tlabel}: "
            "protected from decay and unable to become Undead for 10 days; raise-dead time limits paused."
        )
        return True
