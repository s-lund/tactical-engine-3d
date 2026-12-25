"""Typed SRD 5.2 trap runtime for WorldSession.

Rules: Gameplay Toolbox → Traps (pp199–201), Playing the Game → Damage and Healing,
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from models import Unit, WorldActionView
from srd.equipment import WEAPONS
from srd.saves import resolve_save
from srd.traps import SRD_TRAPS, TrapSpecDef

if TYPE_CHECKING:
    from adventure.ir import TrapIR
    from adventure.world import WorldSession

_ABILITY_ATTR = {
    "STR": "strength",
    "DEX": "dexterity",
    "CON": "constitution",
}

_WEDGE_ITEMS = frozenset({"crowbar", "pry_bar", "iron_spike", "item.crowbar", "item.pry_bar"})


class TypedTrapsWorld:
    def _typed_trap_store(self: WorldSession) -> dict[str, dict]:
        return self.equipment_state.setdefault("typed_traps", {})

    def _typed_trap_state(self: WorldSession, trap_id: str) -> dict:
        store = self._typed_trap_store()
        if trap_id not in store:
            store[trap_id] = {
                "status": "armed",
                "detected": False,
                "glyph_studied": False,
                "plate_found": False,
                "triggers": 0,
                "trapped_unit_id": None,
            }
        return store[trap_id]

    def _typed_traps_at(self: WorldSession, location_id: str | None = None) -> list[TrapIR]:
        loc_id = location_id or self.location_id
        found = [t for t in getattr(self.ir, "traps", []) if t.location == loc_id]
        loc = self.ir.location(loc_id)
        for ref in loc.contains:
            if not ref.startswith("container."):
                continue
            container = self.ir.container(ref)
            if container.trap_spec is not None and container.id not in self.opened:
                if (container.hidden_under or container.perception_dc) and container.id not in self.revealed_containers:
                    continue
                found.append(container.trap_spec)
        return found

    def _find_typed_trap(self: WorldSession, trap_id: str) -> TrapIR:
        for trap in getattr(self.ir, "traps", []):
            if trap.id == trap_id:
                return trap
        for container in self.ir.containers:
            if container.trap_spec is not None and container.trap_spec.id == trap_id:
                return container.trap_spec
        raise ValueError(f"Unknown trap: {trap_id}")

    def _has_wedge_tool(self: WorldSession) -> bool:
        if any(self._has_item(item_id) for item_id in ("item.crowbar", "item.pry_bar")):
            return True
        return any(
            slot.record and any(s.id in _WEDGE_ITEMS and s.qty > 0 for s in slot.record.carried)
            for slot in self.party_slots
        )

    def _has_sharp_tool(self: WorldSession) -> bool:
        if self._has_tools():
            return True
        for slot in self.party_slots:
            if not slot.record:
                continue
            for stack in slot.record.carried:
                if stack.qty <= 0:
                    continue
                w = WEAPONS.get(stack.id)
                if w and w.damage_type in {"slashing", "piercing"}:
                    return True
        return any(
            getattr(u, "damage_type", "") in {"slashing", "piercing"}
            for u in self._party_actors()
            if getattr(u, "hp", 0) > 0 and not getattr(u, "dead", False)
        )

    def _has_slashing_weapon(self: WorldSession) -> bool:
        for slot in self.party_slots:
            if not slot.record:
                continue
            for stack in slot.record.carried:
                if stack.qty <= 0:
                    continue
                w = WEAPONS.get(stack.id)
                if w and w.damage_type == "slashing":
                    return True
        return any(
            getattr(u, "damage_type", "") == "slashing"
            for u in self._party_actors()
            if getattr(u, "hp", 0) > 0 and not getattr(u, "dead", False)
        )

    def _has_rope_or_climb(self: WorldSession, unit: Unit | None) -> bool:
        if unit is not None and (
            "spider_climb" in unit.conditions
            or (unit.class_kit == "rogue" and unit.subclass == "thief" and unit.class_level >= 3)
        ):
            return True
        return any(
            slot.record and any(s.id == "rope" and s.qty > 0 for s in slot.record.carried)
            for slot in self.party_slots
        )

    def _has_trapped_hero(self: WorldSession) -> bool:
        return any(
            self._typed_trap_state(t.id).get("trapped_unit_id")
            for t in self._typed_traps_at()
        )

    def _typed_trap_actions(self: WorldSession) -> list[WorldActionView]:
        actions: list[WorldActionView] = []
        units = self._resource_units()
        for trap in self._typed_traps_at():
            spec: TrapSpecDef = SRD_TRAPS[trap.kind]
            st = self._typed_trap_state(trap.id)
            title = trap.label or spec.name

            # 1) Escape controls when a hero is trapped in a net or pit
            trapped_id = st.get("trapped_unit_id")
            if trapped_id:
                trapped_unit = units.get(trapped_id)
                hero_name = trapped_unit.name if trapped_unit else "hero"
                esc_dc = (spec.escape_dc_by_tier or {}).get(trap.tier, 10)
                if trap.kind == "falling_net":
                    actions.append(WorldActionView(
                        id=f"trap-escape:{trap.id}:athletics",
                        label=f"Free {hero_name} from {title} (Athletics DC {esc_dc})",
                        verb="trap",
                    ))
                    if self._has_slashing_weapon():
                        actions.append(WorldActionView(
                            id=f"trap-escape:{trap.id}:cut",
                            label=f"Cut {hero_name} free from {title} (slashing weapon)",
                            verb="trap",
                        ))
                elif trap.kind in {"hidden_pit", "spiked_pit"}:
                    if self._has_rope_or_climb(trapped_unit):
                        actions.append(WorldActionView(
                            id=f"trap-escape:{trap.id}:climb",
                            label=f"Pull {hero_name} out of {title} (rope / climb)",
                            verb="trap",
                        ))
                    actions.append(WorldActionView(
                        id=f"trap-escape:{trap.id}:athletics",
                        label=f"Climb out of {title} (Athletics DC {esc_dc})",
                        verb="trap",
                    ))
                continue

            if st["status"] != "armed":
                continue

            detect_dc = trap.detect_dc or spec.detect_dc
            # 2) Search / Study detection
            if not st["detected"]:
                verb_label = "Study" if spec.detect_skill == "investigation" else "Search"
                actions.append(WorldActionView(
                    id=f"trap-search:{trap.id}",
                    label=f"{verb_label} for hazards near {title} ({spec.detect_skill.title()} DC {detect_dc})",
                    verb="search",
                ))
            elif trap.kind == "fire_casting_statue":
                if not st["glyph_studied"]:
                    actions.append(WorldActionView(
                        id=f"trap-study:{trap.id}",
                        label=f"Study glyph on {title} (Arcana DC 15)",
                        verb="examine",
                    ))
                if not st["plate_found"]:
                    actions.append(WorldActionView(
                        id=f"trap-search:{trap.id}",
                        label=f"Search floor plate by {title} (Perception DC 15)",
                        verb="search",
                    ))

            # 3) Disarm controls once detected (or container lock needle)
            if not st["detected"]:
                continue

            if trap.kind == "poisoned_needle":
                dc = trap.disarm_dc or 15
                actions.append(WorldActionView(
                    id=f"trap-disarm:{trap.id}:disarm",
                    label=f"Disarm {title} (Sleight of Hand / Thieves' Tools DC {dc}; failure triggers)",
                    verb="disarm",
                ))
            elif trap.kind in {"falling_net", "collapsing_roof"}:
                actions.append(WorldActionView(
                    id=f"trap-disarm:{trap.id}:cut",
                    label=f"Cut and disarm {title} trip wire",
                    verb="disarm",
                ))
            elif trap.kind in {"hidden_pit", "spiked_pit"}:
                has_wedge = self._has_wedge_tool()
                actions.append(WorldActionView(
                    id=f"trap-disarm:{trap.id}:wedge",
                    label=f"Wedge {title} lid shut",
                    verb="disarm",
                    enabled=has_wedge,
                    reason=None if has_wedge else "Need an iron spike, crowbar, or pry bar",
                ))
            elif trap.kind == "fire_casting_statue":
                if st["glyph_studied"]:
                    sharp = self._has_sharp_tool()
                    actions.append(WorldActionView(
                        id=f"trap-disarm:{trap.id}:deface",
                        label=f"Deface fire glyph on {title}",
                        verb="disarm",
                        enabled=sharp,
                        reason=None if sharp else "Need a sharp weapon or tool",
                    ))
                if st["plate_found"]:
                    has_wedge = self._has_wedge_tool()
                    actions.append(WorldActionView(
                        id=f"trap-disarm:{trap.id}:wedge",
                        label=f"Wedge {title} pressure plate",
                        verb="disarm",
                        enabled=has_wedge,
                        reason=None if has_wedge else "Need an iron spike, crowbar, or pry bar",
                    ))
            elif trap.kind == "poisoned_darts":
                actions.append(WorldActionView(
                    id=f"trap-disarm:{trap.id}:plug",
                    label=f"Plug wall dart holes ({title})",
                    verb="disarm",
                ))
                has_wedge = self._has_wedge_tool()
                actions.append(WorldActionView(
                    id=f"trap-disarm:{trap.id}:wedge",
                    label=f"Wedge {title} pressure plate",
                    verb="disarm",
                    enabled=has_wedge,
                    reason=None if has_wedge else "Need an iron spike, crowbar, or pry bar",
                ))
        return actions

    def _typed_trap_action(self: WorldSession, action_id: str) -> None:
        parts = action_id.split(":")
        kind_op = parts[0]
        trap = self._find_typed_trap(parts[1])
        spec = SRD_TRAPS[trap.kind]
        st = self._typed_trap_state(trap.id)
        title = trap.label or spec.name

        if kind_op == "trap-search":
            if trap.kind == "fire_casting_statue" and st["detected"]:
                result = self._roll_party_skill("perception", 15)
                if result.success:
                    st["plate_found"] = True
                    self._note_learned(f"You spot the floor pressure plate connected to {title}.")
                else:
                    self._note_learned(f"You find no floor trigger near {title}.")
                self._elapse(1)
                return
            dc = trap.detect_dc or spec.detect_dc
            result = self._roll_party_skill(spec.detect_skill, dc)
            if result.success:
                st["detected"] = True
                if trap.kind == "fire_casting_statue":
                    if result.total >= 15:
                        st["plate_found"] = True
                        self._note_learned(
                            f"You spot a tiny glyph on {title} and its floor pressure plate."
                        )
                    else:
                        self._note_learned(f"You spot a tiny hidden glyph carved on {title}.")
                else:
                    self._note_learned(f"Trap detected: {title} ({spec.nature}).")
            else:
                self._note_learned(f"Nothing unusual stands out near {title}.")
            self._elapse(1)
            return

        if kind_op == "trap-study":
            if trap.kind != "fire_casting_statue" or not st["detected"]:
                raise ValueError("Detect the glyph before studying it.")
            result = self._roll_party_skill("arcana", 15)
            if result.success:
                st["glyph_studied"] = True
                self._note_learned(f"Arcana reveals the glyph on {title} means 'fire' — defacing it will disarm the statue.")
            else:
                self._note_learned(f"The glyph on {title} remains unclear.")
            self._elapse(1)
            return

        if kind_op == "trap-disarm":
            method = parts[2]
            if st["status"] != "armed":
                raise ValueError("That trap is no longer armed.")
            if not st["detected"]:
                raise ValueError("Detect the trap before disarming it.")
            if trap.kind == "poisoned_needle" and method == "disarm":
                dc = trap.disarm_dc or 15
                skill = "thieves_tools" if self._has_tools() else "sleight_of_hand"
                result = self._roll_party_skill(skill, dc)
                if result.success:
                    st["status"] = "disarmed"
                    self._note_learned(f"{title} disarmed.")
                else:
                    handler = self._best_skill_actor(skill)
                    self._trigger_typed_trap(trap, handler=handler)
                self._elapse(1)
                return
            if trap.kind in {"falling_net", "collapsing_roof"} and method == "cut":
                st["status"] = "disarmed"
                self._note_learned(f"Trip wire cut: {title} is disarmed.")
                self._elapse(1)
                return
            if method == "wedge":
                if not self._has_wedge_tool():
                    raise ValueError("Need an iron spike, crowbar, or pry bar.")
                if trap.kind == "fire_casting_statue" and not st["plate_found"]:
                    raise ValueError("Locate the pressure plate first.")
                st["status"] = "disarmed"
                self._note_learned(f"{title} wedged shut and disarmed.")
                self._elapse(1)
                return
            if trap.kind == "fire_casting_statue" and method == "deface":
                if not st["glyph_studied"]:
                    raise ValueError("Study the glyph before defacing it.")
                if not self._has_sharp_tool():
                    raise ValueError("Need a sharp weapon or tool to deface the glyph.")
                st["status"] = "disarmed"
                self._note_learned(f"Fire glyph defaced: {title} is disarmed.")
                self._elapse(1)
                return
            if trap.kind == "poisoned_darts" and method == "plug":
                st["status"] = "disarmed"
                self._note_learned(f"Wall dart tubes plugged: {title} is disarmed.")
                self._elapse(1)
                return
            raise ValueError(f"Unsupported disarm method '{method}' for {trap.kind}.")

        if kind_op == "trap-escape":
            method = parts[2]
            trapped_id = st.get("trapped_unit_id")
            if not trapped_id:
                raise ValueError("No hero is currently trapped here.")
            units = self._resource_units()
            trapped_unit = units.get(trapped_id)
            hero_name = trapped_unit.name if trapped_unit else "hero"
            if trap.kind == "falling_net":
                if method == "cut":
                    if not self._has_slashing_weapon():
                        raise ValueError("Need a slashing weapon to cut the net.")
                    st["trapped_unit_id"] = None
                    if trapped_unit and "restrained" in trapped_unit.conditions:
                        trapped_unit.conditions = [c for c in trapped_unit.conditions if c != "restrained"]
                    self._note_learned(f"The weighted net is cut away, freeing {hero_name}.")
                    self._elapse(1)
                    return
                if method == "athletics":
                    dc = (spec.escape_dc_by_tier or {}).get(trap.tier, 10)
                    result = self._roll_party_skill("athletics", dc)
                    if result.success:
                        st["trapped_unit_id"] = None
                        if trapped_unit and "restrained" in trapped_unit.conditions:
                            trapped_unit.conditions = [c for c in trapped_unit.conditions if c != "restrained"]
                        self._note_learned(f"{hero_name} breaks free of {title}.")
                    else:
                        self._note_learned(f"{hero_name} remains entangled in {title}.")
                    self._elapse(1)
                    return
            if trap.kind in {"hidden_pit", "spiked_pit"}:
                if method == "climb":
                    if not self._has_rope_or_climb(trapped_unit):
                        raise ValueError("Need rope or climbing magic/speed.")
                    st["trapped_unit_id"] = None
                    self._note_learned(f"{hero_name} is hauled safely out of {title}.")
                    self._elapse(1)
                    return
                if method == "athletics":
                    dc = (spec.escape_dc_by_tier or {}).get(trap.tier, 10)
                    result = self._roll_party_skill("athletics", dc)
                    if result.success:
                        st["trapped_unit_id"] = None
                        self._note_learned(f"{hero_name} climbs out of {title}.")
                    else:
                        self._note_learned(f"{hero_name} slips back into {title}.")
                    self._elapse(1)
                    return
            raise ValueError(f"Unsupported escape method '{method}'.")

        raise ValueError(f"Unknown trap action: {action_id}")

    def _trigger_typed_trap(
        self: WorldSession,
        trap: TrapIR,
        *,
        handler: Unit | None = None,
        remote_safe: bool = False,
    ) -> bool:
        """Fire a typed SRD 5.2 trap. Returns True if a hero was immobilized/pitted."""
        spec = SRD_TRAPS[trap.kind]
        st = self._typed_trap_state(trap.id)
        if st["status"] != "armed":
            return False
        title = trap.label or spec.name

        if remote_safe:
            st["triggers"] += 1
            max_t = trap.max_triggers if trap.max_triggers is not None else spec.default_max_triggers
            if spec.reset == "inert_after_trigger" or (spec.reset == "rearm_until" and max_t and st["triggers"] >= max_t):
                st["status"] = "inert"
            self._note_learned(f"Mage Hand triggers {title} harmlessly from 30 feet away.")
            return False

        living = [u for u in self._party_actors() if isinstance(u, Unit) and u.hp > 0 and not u.dead]
        if not living:
            return False
        targets = living if spec.target_mode == "party" else [handler if handler in living else living[0]]

        from game import GameSession
        simulation = GameSession(rng=random.Random(0))
        simulation.clear_arena()
        simulation.rng = self.rng
        simulation.units = self._resource_units()

        # Roll shared damage once for all targets (SRD 5.2 Saving Throws and Damage).
        primary = spec.primary_damage_by_tier.get(trap.tier) if spec.primary_damage_by_tier else None
        secondary = spec.secondary_damage_by_tier.get(trap.tier) if spec.secondary_damage_by_tier else None
        dart_count = self.dice.roll(1, spec.dart_count_die) if spec.dart_count_die else 1
        primary_roll = (
            self.dice.roll(primary.dice * dart_count, primary.die)
            if primary is not None
            else 0
        )
        secondary_roll = (
            self.dice.roll(secondary.dice, secondary.die)
            if secondary is not None
            else 0
        )

        save_dc = spec.save_dc_by_tier.get(trap.tier, 0)
        immobilized = False
        summaries: list[str] = []

        for target in targets:
            saved = False
            if spec.save_ability is not None:
                if trap.kind == "falling_net" and target.size in {"huge", "gargantuan"}:
                    saved = True
                else:
                    score = int(getattr(target, _ABILITY_ATTR[spec.save_ability]))
                    res = resolve_save(
                        self.dice,
                        score=score,
                        dc=save_dc,
                        ability=spec.save_ability,
                        target=target,
                        condition=spec.condition,
                    )
                    saved = res.success

            before_hp = target.hp
            feather_saved_by = None
            if (
                trap.kind in {"hidden_pit", "spiked_pit"}
                and "flag.feather_fall_off" not in self.flags
            ):
                from srd.w4_utility import unit_ability_ids_readonly
                for reactor in living:
                    if not self._w4_caster_eligible(reactor):
                        continue
                    if "feather_fall" not in unit_ability_ids_readonly(reactor):
                        continue
                    ok, _r, _lbl = self._w4_slot_status(reactor, "feather_fall", 1)
                    if ok:
                        cost_note = self._w4_spend_slot_or_free(reactor, "feather_fall", 1)
                        feather_saved_by = (reactor.name, cost_note)
                        break
            if feather_saved_by is None:
                if primary is not None:
                    dmg = (
                        (0 if spec.on_success == "no_damage" else primary_roll // 2)
                        if saved
                        else primary_roll
                    )
                    if dmg > 0:
                        simulation._hurt(target, dmg, self.dice, damage_type=primary.damage_type)
                if secondary is not None and not saved:
                    if secondary_roll > 0:
                        simulation._hurt(target, secondary_roll, self.dice, damage_type=secondary.damage_type)

            self.party_hp[target.id] = (target.hp, target.hp_max)
            lost = before_hp - target.hp

            cond_note = ""
            if not saved and spec.condition and target.hp > 0:
                if spec.condition not in target.condition_immunities:
                    if spec.condition not in target.conditions:
                        target.conditions.append(spec.condition)
                    if spec.condition_rounds > 0:
                        target.timed_conditions[spec.condition] = max(
                            target.timed_conditions.get(spec.condition, 0),
                            spec.condition_rounds,
                        )
                    cond_note = f", {spec.condition}"
                    if trap.kind == "falling_net":
                        st["trapped_unit_id"] = target.id
                        immobilized = True
            elif trap.kind in {"hidden_pit", "spiked_pit"} and not target.dead:
                st["trapped_unit_id"] = target.id
                immobilized = True
                if feather_saved_by is not None:
                    cond_note = f", caught by {feather_saved_by[0]}'s Feather Fall ({feather_saved_by[1]})"
                else:
                    cond_note = ", fell into pit"

            if spec.save_ability is not None:
                outcome_word = "saved" if saved else "failed"
                summaries.append(f"{target.name} {outcome_word} ({lost} dmg{cond_note})")
            else:
                summaries.append(f"{target.name} took {lost} dmg{cond_note}")

        st["triggers"] += 1
        max_t = trap.max_triggers if trap.max_triggers is not None else spec.default_max_triggers
        if spec.reset == "inert_after_trigger" or (spec.reset == "rearm_until" and max_t and st["triggers"] >= max_t):
            st["status"] = "inert"

        dart_prefix = f" ({dart_count} dart{'s' if dart_count != 1 else ''})" if spec.dart_count_die else ""
        self._note_learned(f"{title} triggers{dart_prefix}: " + "; ".join(summaries) + ".")
        from adventure.world_spells_l4_l6.magic_jar import settle
        settle(self)
        if not self._living_party():
            self.quest_failed = True
        return immobilized

    def _trigger_route_traps(self: WorldSession, dest: str) -> bool:
        """Check and trigger any armed route traps guarding travel to `dest`."""
        blocked = False
        for trap in getattr(self.ir, "traps", []):
            if trap.location != self.location_id or trap.trigger != "route":
                continue
            if trap.route_to is not None and trap.route_to != dest:
                continue
            st = self._typed_trap_state(trap.id)
            if st["status"] != "armed":
                continue
            if self._trigger_typed_trap(trap):
                blocked = True
        return blocked
