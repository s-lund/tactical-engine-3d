"""C5 Level 5 class features and Level 3 spell combat resolvers & hooks.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Class features: Font of Inspiration (p. 32), Wild Resurgence (p. 43),
  Faithful Steed / Find Steed (pp. 55, 130–131).
- Level 3 spells: Beacon of Hope (p. 112), Bestow Curse (p. 112–113),
  Call Lightning (p. 114), Counterspell (p. 120), Daylight (p. 122),
  Dispel Magic (p. 124), Haste (p. 139), Hypnotic Pattern (p. 141),
  Lightning Bolt (p. 144), Protection from Energy (p. 157), Sleet Storm (p. 163),
  Slow (p. 163), Spirit Guardians (p. 164–165), Stinking Cloud (p. 165),
  Vampiric Touch (p. 171).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import chebyshev_distance, facing_toward
from feature_choices import choose, use
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, ProjectileSpec, Unit, Vec2
from srd.abilities import get_ability, spellcasting_modifier, unit_spell_save_dc
from srd.c5_classes import (
    STEED_TYPES,
    active_steed_of,
    available_slot_ranks,
    font_of_inspiration_reason,
    make_steed_unit,
    steed_spawn_tiles,
    wild_resurgence_shape_reason,
    wild_resurgence_slot_reason,
)
from srd.c5_l3_spells import (
    BESTOW_CURSE_MODES,
    C5_L3_AREAS,
    C5_L3_FOLLOWUPS,
    C5_L3_SPELLS,
    DISPELLABLE_AREA_SPELLS,
    DISPELLABLE_STATUS_CONDITIONS,
    PROTECTION_ENERGY_TYPES,
    SPIRIT_GUARDIANS_TYPES,
    bolt_cells,
    cube_cells,
    emanation_cells,
    line_cells,
    sphere_cells,
)
from srd.components import requires_somatic_or_material, requires_verbal
from srd.dice import Dice
from srd.feature_rules import incapacitated
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.status import remove_status

if TYPE_CHECKING:
    from game import GameSession


C5_L3_CLASS_ABILITIES = frozenset({
    "font_of_inspiration",
    "wild_resurgence_shape",
    "wild_resurgence_slot",
    "find_steed",
    "steed_healing_touch",
    "steed_fey_step",
    "steed_fell_glare",
})


class C5L3Mixin:
    # ------------------------------------------------------------------
    # Area preview & target helpers for C5 L3 area spells
    # ------------------------------------------------------------------

    def _c5_l3_area_preview(
        self: GameSession, caster: Unit, ability, aim: Vec2
    ) -> tuple[list[tuple[int, int]], list[Unit]] | None:
        if ability.id not in C5_L3_AREAS:
            return None
        origin = (caster.position.x, caster.position.y)
        pt = (aim.x, aim.y)
        if ability.id == "lightning_bolt":
            cells = line_cells(origin, pt, 20, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.id != caster.id and u.hp > 0 and not u.dead
                and u.controller != "scenery" and cell_set & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id == "hypnotic_pattern":
            cells = cube_cells(pt, 6, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.hp > 0 and not u.dead and u.controller != "scenery"
                and cell_set & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id == "sleet_storm":
            cells = sphere_cells(pt, 4, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.hp > 0 and not u.dead and u.controller != "scenery"
                and cell_set & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id == "stinking_cloud":
            cells = sphere_cells(pt, 4, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.hp > 0 and not u.dead and u.controller != "scenery"
                and cell_set & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id in {"call_lightning", "call_lightning_bolt"}:
            cells = bolt_cells(pt, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.hp > 0 and not u.dead and u.controller != "scenery"
                and cell_set & set(u.occupied_cells())
            ]
            return cells, hits
        if ability.id == "slow":
            cells = cube_cells(pt, 8, self.grid)
            cell_set = set(cells)
            hits = [
                u for u in self.units.values()
                if u.hp > 0 and not u.dead and u.controller != "scenery"
                and u.controller != caster.controller
                and cell_set & set(u.occupied_cells())
            ][:6]
            return cells, hits
        if ability.id == "daylight":
            cells = sphere_cells(pt, min(12, max(self.grid.width, self.grid.height)), self.grid)
            return cells, []
        if ability.id in {"find_steed", "steed_fey_step"}:
            cells = [
                (pt[0] + ox, pt[1] + oy)
                for ox in range(2) for oy in range(2)
                if 0 <= pt[0] + ox < self.grid.width and 0 <= pt[1] + oy < self.grid.height
            ]
            return cells, []
        return None

    def _c5_l3_valid_area_origins(self: GameSession, caster: Unit, ability) -> list[tuple[int, int]] | None:
        if ability.id == "find_steed":
            occ = {c for u in self.units.values() if u.hp > 0 and not u.dead for c in u.occupied_cells()}
            return steed_spawn_tiles(caster, self.grid, occ, getattr(self, "void_tiles", set()), range_squares=6)
        if ability.id == "steed_fey_step":
            occ = {c for u in self.units.values() if u.id != caster.id and u.hp > 0 and not u.dead for c in u.occupied_cells()}
            return steed_spawn_tiles(caster, self.grid, occ, getattr(self, "void_tiles", set()), range_squares=12)
        return None

    # ------------------------------------------------------------------
    # Dispatch entry point (called from GameSession._resolve_ability)
    # ------------------------------------------------------------------

    def _resolve_c5_l3_ability(
        self: GameSession,
        caster: Unit,
        ability,
        targets: list[Unit],
        *,
        aim: Vec2 | None = None,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_l3_ability

        return dispatch_c5_l3_ability(self, caster, ability, targets, aim=aim)

    # ------------------------------------------------------------------
    # Shared slot picker helper for Font of Inspiration / Wild Resurgence
    # ------------------------------------------------------------------

    def _pick_slot_to_spend(self: GameSession, caster: Unit, key: str, title: str, prompt: str) -> int | None:
        ranks = available_slot_ranks(caster)
        if not ranks:
            raise ValueError("No spell slots remaining.")
        if len(ranks) == 1:
            return ranks[0]
        options = [
            DecisionOption(id=f"slot_{r}", label=f"Level {r} slot ({getattr(caster, f'spell_slots_{r}')} left)")
            for r in ranks
        ]
        choice, _ = choose(caster, key, title, prompt, options)
        if choice == "skip":
            return None
        return int(choice.removeprefix("slot_"))

    # ------------------------------------------------------------------
    # Step 2: L5 class features (Bard, Druid, Paladin)
    # ------------------------------------------------------------------

    def _resolve_font_of_inspiration(self: GameSession, caster: Unit, ability) -> GameState:
        reason = font_of_inspiration_reason(caster)
        if reason is not None:
            raise ValueError(reason)
        rank = self._pick_slot_to_spend(
            caster, "font_of_inspiration", "Font of Inspiration",
            "Choose a spell slot to expend for 1 Bardic Inspiration use (Skip cancels).",
        )
        if rank is None:
            self._disarm()
            return self.to_state()
        setattr(caster, f"spell_slots_{rank}", getattr(caster, f"spell_slots_{rank}") - 1)
        caster.feature_uses["bardic"] = caster.feature_uses.get("bardic", 0) + 1
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} uses Font of Inspiration (expends Level {rank} slot) to regain 1 Bardic Inspiration.",
        )
        return self.to_state()

    def _resolve_wild_resurgence_shape(self: GameSession, caster: Unit, ability) -> GameState:
        reason = wild_resurgence_shape_reason(caster, used_this_turn="wild_resurgence_shape" in caster.mastery_used)
        if reason is not None:
            raise ValueError(reason)
        rank = self._pick_slot_to_spend(
            caster, "wild_resurgence", "Wild Resurgence",
            "Choose a spell slot to expend for 1 Wild Shape use (Skip cancels).",
        )
        if rank is None:
            self._disarm()
            return self.to_state()
        setattr(caster, f"spell_slots_{rank}", getattr(caster, f"spell_slots_{rank}") - 1)
        caster.feature_uses["wild_shape"] = caster.feature_uses.get("wild_shape", 0) + 1
        caster.mastery_used.append("wild_resurgence_shape")
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} uses Wild Resurgence (expends Level {rank} slot) to regain 1 Wild Shape use.",
        )
        return self.to_state()

    def _resolve_wild_resurgence_slot(self: GameSession, caster: Unit, ability) -> GameState:
        reason = wild_resurgence_slot_reason(caster)
        if reason is not None:
            raise ValueError(reason)
        caster.feature_uses["wild_shape"] -= 1
        caster.feature_uses["wild_resurgence_slot_used"] = 1
        caster.spell_slots_1 += 1
        self._disarm()
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} uses Wild Resurgence (expends 1 Wild Shape) to gain a Level 1 spell slot.",
        )
        return self.to_state()

    def _resolve_find_steed(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose an unoccupied 2×2 space within 30 feet for your steed.")
        valid = self._c5_l3_valid_area_origins(caster, ability) or []
        origin = (aim.x, aim.y)
        if origin not in valid:
            raise ValueError("That 2×2 space is occupied or out of range.")
        choice, _ = choose(
            caster, "find_steed", "Find Steed",
            "Choose your Otherworldly Steed's nature (Skip cancels before spending).",
            [
                DecisionOption(id="celestial", label="Celestial (Radiant Slam · Healing Touch)"),
                DecisionOption(id="fey", label="Fey (Psychic Slam · 60-ft Fey Step)"),
                DecisionOption(id="fiend", label="Fiend (Necrotic Slam · Fell Glare)"),
            ],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        stype = choice if choice in STEED_TYPES else "celestial"
        free_use = caster.feature_uses.get("find_steed_free", 0) > 0
        slot_level = max(2, ability.slot_level)
        if free_use:
            caster.feature_uses["find_steed_free"] -= 1
            self._consume_action(caster, magic=True)
            slot_level = 2
        else:
            self._spend_cast(caster, ability)
        # Replace any existing steed belonging to this caster.
        old = active_steed_of(caster.id, self.units)
        if old is not None:
            self._remove_steed_unit(old)
        steed = make_steed_unit(caster, origin, steed_type=stype, slot_level=slot_level)
        self.units[steed.id] = steed
        caster.spell_modifiers["steed_state"] = {
            "active": True, "steed_type": stype, "slot_level": slot_level, "bonus_used": False,
        }
        # Find Steed p. 130: shares your Initiative count (acts right after you).
        if self.initiative_order and steed.id not in self.initiative_order:
            if caster.id in self.initiative_order:
                idx = self.initiative_order.index(caster.id) + 1
                self.initiative_order.insert(idx, steed.id)
                self.initiative_counts[steed.id] = self.initiative_counts.get(caster.id, 10)
                self.initiative_rolls[steed.id] = list(self.initiative_rolls.get(caster.id, [10]))
                if self.active_unit_id and self.active_unit_id in self.initiative_order:
                    self.initiative_index = self.initiative_order.index(self.active_unit_id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons a {steed.name} (AC {steed.armor_class}, {steed.hp_max} HP).",
        )
        self._queue_ability_playback(
            caster, steed, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset=ability.icon,
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=origin[0], y=origin[1]),
            ),
            target_ids=[steed.id],
        )
        self._refresh_area_projection()
        return self.to_state()

    def _spawn_party_steeds(self: GameSession) -> None:
        """Place active Find Steed mounts (2x2 Large) beside their owners on arena load."""
        occupied = self._occupied()
        for owner in list(self.units.values()):
            if owner.controller != "player" or owner.hp <= 0 or owner.dead or owner.summon_kind:
                continue
            sstate = owner.spell_modifiers.get("steed_state")
            if not isinstance(sstate, dict) or not sstate.get("active"):
                continue
            if active_steed_of(owner.id, self.units) is not None:
                continue
            candidates: list[tuple[int, int]] = []
            for x in range(self.grid.width - 1):
                for y in range(self.grid.height - 1):
                    cells = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
                    if any(not self.grid.is_walkable(cx, cy, occupied) or (cx, cy) in self.void_tiles for cx, cy in cells):
                        continue
                    dist = min(chebyshev_distance((owner.position.x, owner.position.y), c) for c in cells)
                    if dist <= 6:
                        candidates.append((x, y))
            if not candidates:
                continue
            origin = min(
                candidates,
                key=lambda pt: (
                    chebyshev_distance((owner.position.x, owner.position.y), pt),
                    pt[1],
                    pt[0],
                ),
            )
            steed = make_steed_unit(
                owner,
                origin,
                steed_type=str(sstate.get("steed_type") or "celestial"),
                slot_level=int(sstate.get("slot_level") or 2),
            )
            if sstate.get("bonus_used"):
                steed.feature_uses["steed_bonus"] = 0
            self.units[steed.id] = steed
            occupied.update(steed.occupied_cells())

    def _remove_steed_unit(self: GameSession, steed: Unit) -> None:
        self.units.pop(steed.id, None)
        if steed.id in self.initiative_order:
            active_id = self.active_unit_id
            self.initiative_order = [uid for uid in self.initiative_order if uid != steed.id]
            self.initiative_counts.pop(steed.id, None)
            if active_id and active_id in self.initiative_order:
                self.initiative_index = self.initiative_order.index(active_id)
            elif self.initiative_order:
                self.initiative_index = min(self.initiative_index, len(self.initiative_order) - 1)
        owner = self.units.get(steed.summon_owner_id)
        if owner is not None:
            owner.spell_modifiers.pop("steed_state", None)

    def _trigger_steed_life_bond(self: GameSession, healed_unit: Unit, amount: int) -> None:
        """Otherworldly Steed → Life Bond (SRD p. 131): L1+ spell healing within 5 ft also heals steed."""
        if amount <= 0:
            return
        steed = active_steed_of(healed_unit.id, self.units)
        if steed is None or steed.hp >= steed.hp_max or "healing_blocked" in steed.conditions:
            return
        dist = min(
            chebyshev_distance(c1, c2)
            for c1 in healed_unit.occupied_cells()
            for c2 in steed.occupied_cells()
        )
        if dist > 1:
            return
        gained = min(amount, steed.hp_max - steed.hp)
        if gained > 0:
            steed.hp += gained
            self._push_log(
                "heal", actor=healed_unit.name, target=steed.name, heal=gained,
                text=f"Life Bond restores {gained} Hit Points to {steed.name} ({steed.hp}/{steed.hp_max}).",
            )

    def _resolve_steed_healing_touch(self: GameSession, steed: Unit, ability, target: Unit) -> GameState:
        if steed.feature_uses.get("steed_bonus", 0) <= 0:
            raise ValueError("Healing Touch has already been used since your last Long Rest.")
        if target.hp >= target.hp_max or "healing_blocked" in target.conditions:
            raise ValueError("Target cannot regain Hit Points.")
        rank = int((steed.spell_modifiers.get("steed_meta") or {}).get("slot_level", 2))
        dice = Dice(self.rng)
        faces = [8, 8] if "beacon_of_hope" in target.conditions else dice.roll_faces(2, 8)
        raw = sum(faces) + rank
        healed = min(raw, target.hp_max - max(0, target.hp))
        steed.bonus_available = False
        steed.feature_uses["steed_bonus"] = 0
        owner = self.units.get(steed.summon_owner_id)
        if owner and isinstance(owner.spell_modifiers.get("steed_state"), dict):
            owner.spell_modifiers["steed_state"]["bonus_used"] = True
        was_down = target.hp <= 0
        target.hp = min(target.hp_max, max(0, target.hp) + healed)
        if was_down and target.hp > 0:
            self._stand_up(target)
        self._disarm()
        self._push_log(
            "heal", actor=steed.name, target=target.name, heal=healed, attack_name=ability.label,
            text=f"{steed.name} uses Healing Touch on {target.name} (+{healed} HP).",
        )
        self._queue_ability_playback(
            steed, target, ability=ability, outcome="hit", heal=healed,
            impact=ImpactSpec(
                style="heal", asset=ability.icon,
                origin=Vec2(x=steed.position.x, y=steed.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_steed_fey_step(self: GameSession, steed: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose an unoccupied 2×2 destination within 60 feet.")
        valid = self._c5_l3_valid_area_origins(steed, ability) or []
        dest = (aim.x, aim.y)
        if dest not in valid:
            raise ValueError("That destination is occupied or beyond 60 feet.")
        origin = Vec2(x=steed.position.x, y=steed.position.y)
        steed.bonus_available = False
        steed.feature_uses["steed_bonus"] = 0
        owner = self.units.get(steed.summon_owner_id)
        if owner and isinstance(owner.spell_modifiers.get("steed_state"), dict):
            owner.spell_modifiers["steed_state"]["bonus_used"] = True
        steed.position = Vec3_at(dest[0], dest[1])
        self._disarm()
        self._push_log(
            "spell", actor=steed.name, attack_name=ability.label,
            text=f"{steed.name} teleports to ({dest[0]}, {dest[1]}) with Fey Step.",
        )
        self._queue_ability_playback(
            steed, steed, ability=ability, outcome="hit",
            impact=ImpactSpec(style="buff", asset=ability.icon, origin=origin, target=Vec2(x=dest[0], y=dest[1])),
            target_ids=[steed.id],
        )
        self._refresh_area_projection()
        return self.to_state()

    def _resolve_steed_fell_glare(self: GameSession, steed: Unit, ability, target: Unit) -> GameState:
        if steed.feature_uses.get("steed_bonus", 0) <= 0:
            raise ValueError("Fell Glare has already been used since your last Long Rest.")
        dc = int((steed.spell_modifiers.get("steed_meta") or {}).get("owner_spell_dc", 13))
        dice = Dice(self.rng)
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                            condition="frightened", source=steed, units=self.units.values())
        steed.bonus_available = False
        steed.feature_uses["steed_bonus"] = 0
        owner = self.units.get(steed.summon_owner_id)
        if owner and isinstance(owner.spell_modifiers.get("steed_state"), dict):
            owner.spell_modifiers["steed_state"]["bonus_used"] = True
        if not save.success and "frightened" not in target.condition_immunities:
            self._add_status(steed, target, "steed_fell_glare", ["frightened"], rounds=2)
            text = f"{steed.name} uses Fell Glare: {target.name} fails WIS save ({save.total} vs DC {dc}) and is Frightened!"
        else:
            text = f"{steed.name} uses Fell Glare: {target.name} resists ({save.total} vs DC {dc})."
        self._disarm()
        self._push_log("spell", actor=steed.name, target=target.name, attack_name=ability.label, text=text)
        self._queue_ability_playback(
            steed, target, ability=ability, outcome="miss" if save.success else "hit",
            impact=ImpactSpec(
                style="buff", asset=ability.icon,
                origin=Vec2(x=steed.position.x, y=steed.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Step 3: Batch 1 Iconic Level 3 Damage & Control Spells
    # ------------------------------------------------------------------

    def _resolve_spirit_guardians(self: GameSession, caster: Unit, ability) -> GameState:
        if caster.controller == "ai":
            dmg_type = "radiant" if caster.stat_block in {"archon_devers", "tavis_mannann"} else "necrotic"
        else:
            choice, _ = choose(
                caster, "spirit_guardians", "Spirit Guardians",
                "Choose damage type for your protective spirits (Skip cancels before spending).",
                [
                    DecisionOption(id="radiant", label="Radiant (Angelic / Fey spirits)"),
                    DecisionOption(id="necrotic", label="Necrotic (Fiendish spirits)"),
                ],
            )
            if choice == "skip":
                self._disarm()
                return self.to_state()
            dmg_type = choice if choice in SPIRIT_GUARDIANS_TYPES else "radiant"
        self._begin_concentration(caster, ability, [caster])
        self._spend_cast(caster, ability)
        rank = max(3, ability.slot_level)
        cells = emanation_cells(caster, 3, self.grid)
        area = AreaEffect(
            id=f"spirit_guardians:{caster.id}",
            ability_id="spirit_guardians",
            source_id=caster.id,
            slot_level=rank,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            rounds_left=ability.duration_rounds,
            meta={"damage_type": dmg_type, "slot_level": rank, "hit_this_turn": []},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "spirit_guardians"] + [area]
        if "spirit_guardians" not in caster.conditions:
            caster.conditions.append("spirit_guardians")
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons {dmg_type.title()} Spirit Guardians (15-ft Emanation, {rank}d8 {dmg_type.title()}).",
        )
        # Immediately trigger on enemies currently inside the Emanation (SRD p. 165).
        self._trigger_spirit_guardians_area(caster, area)
        self._sync_spirit_guardians_slow()
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="spirit_guardians",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _trigger_spirit_guardians_area(self: GameSession, caster: Unit, area: AreaEffect, *, only_unit: Unit | None = None) -> None:
        """Apply Spirit Guardians 3d8 (+1d8/slot) WIS save once per turn per hostile inside."""
        tile_set = {(t.x, t.y) for t in area.tiles}
        hit_ids = list(area.meta.get("hit_this_turn", []))
        dmg_type = str(area.meta.get("damage_type", "radiant"))
        dice_count = max(3, int(area.meta.get("slot_level", 3)))
        dc = unit_spell_save_dc(caster, "spirit_guardians")
        dice = Dice(self.rng)
        candidates = [only_unit] if only_unit is not None else list(self.units.values())
        for target in candidates:
            if (
                target is None or target.id == caster.id or target.controller == caster.controller
                or target.controller == "scenery" or target.hp <= 0 or target.dead
                or target.id in hit_ids
            ):
                continue
            if not (tile_set & set(target.occupied_cells())):
                continue
            hit_ids.append(target.id)
            save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                                source=caster, units=self.units.values())
            raw = dice.roll(dice_count, 8)
            dmg = raw // 2 if save.success else raw
            dealt = self._hurt(target, dmg, dice, damage_type=dmg_type, source=caster, spell="spirit_guardians")
            outcome = "saves for half" if save.success else "fails WIS save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name="Spirit Guardians",
                text=f"Spirit Guardians: {target.name} {outcome} ({save.total} vs DC {dc}) and takes {dealt} {dmg_type.title()} damage.",
            )
        area.meta["hit_this_turn"] = hit_ids

    def _sync_spirit_guardians_aura(self: GameSession, moved_unit: Unit) -> None:
        """Move Spirit Guardians Emanation with its caster and check enemy entries."""
        # If the caster moved, recenter their emanation and hit newly overlapped enemies.
        for area in moved_unit.area_effects:
            if area.ability_id == "spirit_guardians":
                cells = emanation_cells(moved_unit, 3, self.grid)
                area.origin = Vec2(x=moved_unit.position.x, y=moved_unit.position.y)
                area.tiles = [Vec2(x=x, y=y) for x, y in cells]
                self._trigger_spirit_guardians_area(moved_unit, area)
        # If another creature moved into an enemy's Spirit Guardians emanation, trigger save.
        for source in list(self.units.values()):
            if source.id == moved_unit.id or source.controller == moved_unit.controller:
                continue
            for area in source.area_effects:
                if area.ability_id == "spirit_guardians":
                    self._trigger_spirit_guardians_area(source, area, only_unit=moved_unit)
        self._sync_spirit_guardians_slow()

    def _sync_spirit_guardians_slow(self: GameSession) -> None:
        """Maintain `spirit_guardians_slow` condition on enemies inside any Spirit Guardians emanation."""
        for unit in self.units.values():
            if unit.controller == "scenery" or unit.dead:
                continue
            in_enemy_sg = False
            u_cells = set(unit.occupied_cells())
            for source in self.units.values():
                if source.controller == unit.controller or source.hp <= 0 or source.dead:
                    continue
                for area in source.area_effects:
                    if area.ability_id == "spirit_guardians":
                        if u_cells & {(t.x, t.y) for t in area.tiles}:
                            in_enemy_sg = True
                            break
                if in_enemy_sg:
                    break
            if in_enemy_sg and "spirit_guardians_slow" not in unit.conditions:
                unit.conditions.append("spirit_guardians_slow")
            elif not in_enemy_sg and "spirit_guardians_slow" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "spirit_guardians_slow"]

    def _resolve_lightning_bolt(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a direction for Lightning Bolt.")
        origin = (caster.position.x, caster.position.y)
        cells = line_cells(origin, (aim.x, aim.y), 20, self.grid)
        if not cells:
            raise ValueError("Choose a tile away from yourself to direct Lightning Bolt.")
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.id != caster.id and u.hp > 0 and not u.dead
            and u.controller != "scenery" and cell_set & set(u.occupied_cells())
        ]
        caster.facing = facing_toward(origin, (aim.x, aim.y))
        self._spend_cast(caster, ability)
        rank = max(3, int(getattr(ability, "paid_slot_level", None) or ability.slot_level))
        dice_count = 8 + (rank - 3)
        dice = Dice(self.rng)
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=dice_count, die_sides=6, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(dice_count, 6)
        dc = unit_spell_save_dc(caster, ability.id)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} unleashes {ability.label} ({dice_count}d6 = {raw} Lightning).",
        )
        for target in targets:
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._hurt(target, dmg, dice, damage_type="lightning", source=caster, spell="lightning_bolt")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"{target.name} {note} ({save.total} vs DC {dc}) and takes {dealt} Lightning damage.",
            )
        end_pt = cells[-1]
        self._queue_ability_playback(
            caster, targets[0] if targets else caster, ability=ability, outcome="hit",
            projectile=ProjectileSpec(
                asset="lightning_bolt",
                facing=caster.facing,
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=end_pt[0], y=end_pt[1]),
                miss_end=Vec2(x=end_pt[0], y=end_pt[1]),
            ),
            impact=ImpactSpec(
                style="column", asset="lightning_bolt",
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=end_pt[0], y=end_pt[1]),
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[t.id for t in targets],
        )
        return self.to_state()

    def _resolve_hypnotic_pattern(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 120 feet for Hypnotic Pattern.")
        cells = cube_cells((aim.x, aim.y), 6, self.grid)
        cell_set = set(cells)
        candidates = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
            and "blinded" not in u.conditions
        ]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        affected: list[Unit] = []
        self._begin_concentration(caster, ability, [])
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} weaves a shimmering {ability.label}.",
        )
        for target in candidates:
            if "charmed" in target.condition_immunities:
                self._push_log("check", actor=target.name, text=f"{target.name} is immune to Charmed.")
                continue
            from srd.epic_boons import truesight_range_squares
            if truesight_range_squares(target) > 0:
                self._push_log(
                    "check",
                    actor=target.name,
                    attack_name=ability.label,
                    text=f"{target.name}'s Truesight automatically sees through the visual illusion of Hypnotic Pattern!",
                )
                continue
            save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                                condition="charmed", source=caster, units=self.units.values())
            if not save.success:
                self._add_status(
                    caster, target, "hypnotic_pattern",
                    ["hypnotic_pattern", "charmed", "incapacitated"],
                    rounds=ability.duration_rounds,
                )
                affected.append(target)
                self._push_log(
                    "save", actor=caster.name, target=target.name, attack_name=ability.label,
                    text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Charmed and Incapacitated!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Hypnotic Pattern ({save.total} vs DC {dc}).",
                )
        caster.concentration_target_ids = [u.id for u in affected]
        self._queue_ability_playback(
            caster, affected[0] if affected else caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="hypnotic_pattern",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[u.id for u in affected],
        )
        return self.to_state()

    def _resolve_shake_awake(self: GameSession, actor: Unit, ability, target: Unit) -> GameState:
        if "eyebite_asleep" in target.conditions:  # Eyebite p. 129, rules/SRD_CC_v5.2.pdf.
            self._consume_action(actor, magic=False)
            self._end_eyebite_sleep(target)
            self._disarm()
            self._push_log(
                "buff", actor=actor.name, target=target.name, attack_name=ability.label,
                text=f"{actor.name} shakes {target.name} awake from Eyebite's sleep.",
            )
            return self.to_state()
        if "hypnotic_pattern" not in target.conditions:
            raise ValueError("Target is not affected by Hypnotic Pattern.")
        self._consume_action(actor, magic=False)
        remove_status(target, spell="hypnotic_pattern")
        target.conditions = [c for c in target.conditions if c != "hypnotic_pattern"]
        self._disarm()
        self._push_log(
            "buff", actor=actor.name, target=target.name, attack_name=ability.label,
            text=f"{actor.name} shakes {target.name} out of the Hypnotic Pattern stupor.",
        )
        return self.to_state()

    def _resolve_sleet_storm(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 150 feet for Sleet Storm.")
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        self._begin_concentration(caster, ability, [caster])
        self._spend_cast(caster, ability)
        area = AreaEffect(
            id=f"sleet_storm:{caster.id}",
            ability_id="sleet_storm",
            source_id=caster.id,
            slot_level=max(3, ability.slot_level),
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            rounds_left=ability.duration_rounds,
            meta={"difficult_terrain": True, "heavily_obscured": True},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "sleet_storm"] + [area]
        # Douse exposed flames in the area (SRD p. 163).
        tile_set = set(cells)
        for u in self.units.values():
            if tile_set & set(u.occupied_cells()) and u.carried_light:
                u.carried_light = {}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} summons a freezing {ability.label} (Heavily Obscured, Difficult Terrain).",
        )
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="sleet_storm",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _trigger_sleet_storm_save(self: GameSession, unit: Unit, caster: Unit) -> None:
        """Sleet Storm p. 163: DEX save or fall Prone and lose Concentration."""
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            return
        dc = unit_spell_save_dc(caster, "sleet_storm")
        dice = Dice(self.rng)
        save = resolve_save(dice, target=unit, score=unit.dexterity, dc=dc, ability="DEX",
                            source=caster, units=self.units.values())
        if not save.success:
            if "prone" not in unit.conditions and "prone" not in unit.condition_immunities:
                unit.conditions.append("prone")
            broke = bool(unit.concentrating_ability)
            if broke:
                self._end_concentration(unit.id)
            extra = " and loses Concentration" if broke else ""
            self._push_log(
                "save", actor=caster.name, target=unit.name, attack_name="Sleet Storm",
                text=f"Sleet Storm: {unit.name} slips on ice ({save.total} vs DC {dc}), falls Prone{extra}!",
            )
        else:
            self._push_log(
                "check", actor=unit.name, attack_name="Sleet Storm",
                text=f"Sleet Storm: {unit.name} keeps footing ({save.total} vs DC {dc}).",
            )

    def _resolve_stinking_cloud(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 90 feet for Stinking Cloud.")
        cells = sphere_cells((aim.x, aim.y), 4, self.grid)
        self._begin_concentration(caster, ability, [caster])
        self._spend_cast(caster, ability)
        area = AreaEffect(
            id=f"stinking_cloud:{caster.id}",
            ability_id="stinking_cloud",
            source_id=caster.id,
            slot_level=max(3, ability.slot_level),
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            rounds_left=ability.duration_rounds,
            meta={"heavily_obscured": True},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "stinking_cloud"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} conjures a nauseating {ability.label} (Heavily Obscured).",
        )
        self._refresh_area_projection()
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="stinking_cloud",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _trigger_stinking_cloud_save(self: GameSession, unit: Unit, caster: Unit) -> None:
        """Stinking Cloud p. 165: turn-start CON save or Poisoned + no Action/Bonus Action."""
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            return
        if "poisoned" in unit.condition_immunities or "poison" in unit.damage_immunities:
            return
        dc = unit_spell_save_dc(caster, "stinking_cloud")
        dice = Dice(self.rng)
        save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON",
                            condition="poisoned", source=caster, units=self.units.values())
        if not save.success:
            self._add_status(caster, unit, "stinking_cloud", ["poisoned", "stinking_cloud_poisoned"], rounds=1)
            unit.action_available = False
            unit.bonus_available = False
            self._push_log(
                "save", actor=caster.name, target=unit.name, attack_name="Stinking Cloud",
                text=f"Stinking Cloud: {unit.name} retches ({save.total} vs DC {dc}) — Poisoned and loses Action & Bonus Action this turn!",
            )
        else:
            self._push_log(
                "check", actor=unit.name, attack_name="Stinking Cloud",
                text=f"Stinking Cloud: {unit.name} resists nausea ({save.total} vs DC {dc}).",
            )

    def _resolve_call_lightning(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a point within 120 feet to strike with Call Lightning.")
        is_recast = ability.id == "call_lightning_bolt"
        if is_recast:
            if caster.concentrating_ability != "call_lightning":
                raise ValueError("Call Lightning is not active.")
            rank = int((caster.spell_modifiers.get("call_lightning") or {}).get("slot_level", 3))
            self._consume_action(caster, magic=True)
        else:
            rank = max(3, ability.slot_level)
            self._begin_concentration(caster, ability, [caster])
            self._spend_cast(caster, ability)
            caster.spell_modifiers["call_lightning"] = {"slot_level": rank}
        cells = bolt_cells((aim.x, aim.y), self.grid)
        cell_set = set(cells)
        targets = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and cell_set & set(u.occupied_cells())
        ]
        dice = Dice(self.rng)
        dice_count = 3 + max(0, rank - 3)
        raw = dice.roll(dice_count, 10)
        dc = unit_spell_save_dc(caster, "call_lightning")
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} calls down a bolt of lightning ({dice_count}d10 = {raw} Lightning)!",
        )
        for target in targets:
            save = resolve_save(dice, target=target, score=target.dexterity, dc=dc, ability="DEX",
                                source=caster, units=self.units.values())
            dmg = raw // 2 if save.success else raw
            dealt = self._hurt(target, dmg, dice, damage_type="lightning", source=caster, spell="call_lightning")
            note = "saves for half" if save.success else "fails DEX save"
            self._push_log(
                "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=ability.label,
                text=f"{target.name} {note} ({save.total} vs DC {dc}) and takes {dealt} Lightning damage.",
            )
        self._queue_ability_playback(
            caster, targets[0] if targets else caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="column", asset="call_lightning",
                origin=Vec2(x=aim.x, y=aim.y), target=aim,
                tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[t.id for t in targets],
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Step 4: Batch 2 & 3 Level 3 Buffs, Reactions, Debuffs & Utility
    # ------------------------------------------------------------------

    def _resolve_haste(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        self._begin_concentration(caster, ability, [target])
        self._spend_cast(caster, ability)
        self._add_status(caster, target, "haste", ["hasted"], rounds=ability.duration_rounds)
        # Grant the immediate Haste extra Action if target's turn is right now or hasn't started.
        if target.id == self.active_unit_id or target.id == caster.id:
            target.extra_action = True
            target.spell_modifiers["haste"] = {"action_ready": True}
            from srd.mastery import effective_speed
            target.movement_remaining = min(effective_speed(target), target.movement_remaining + target.movement_max)
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} casts Haste on {target.name} (Speed ×2, +2 AC, Adv DEX saves, +1 Haste Action).",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="haste",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _apply_haste_lethargy(self: GameSession, target: Unit) -> None:
        """Haste p. 139: when Haste ends, target is Incapacitated & Speed 0 until end of its next turn."""
        if target.dead or target.hp <= 0:
            return
        if "haste_lethargic" not in target.conditions:
            target.conditions.append("haste_lethargic")
        target.spell_modifiers.pop("haste", None)
        target.action_available = False
        target.bonus_available = False
        target.extra_action = False
        target.movement_remaining = 0
        self._push_log(
            "save", actor=target.name, attack_name="Haste",
            text=f"Haste fades: lethargy washes over {target.name} (Incapacitated & Speed 0 until end of next turn).",
        )

    def _offer_counterspell(self: GameSession, caster: Unit, ability) -> bool:
        """Counterspell p. 120: offer Reaction to seeing hostiles within 60 ft.

        Returns True if the spell was successfully countered (caller wastes action,
        does NOT spend slot per SRD 5.2 p. 120).
        """
        if ability.kind not in {"spell", "cantrip"}:
            return False
        if ability.id in {"counterspell", "call_lightning_bolt", "vampiric_touch_strike", "flame_blade_attack", "hurl_flame"}:
            return False
        # Subtle Spell with no costly M removes all perceivable V/S/M components (SRD p. 67 & p. 120).
        if ability.metamagic == "subtle":
            from srd.components import has_costly_or_consumed_material
            if not has_costly_or_consumed_material(ability.id, ability.kind):
                return False
        if not (requires_verbal(ability.id, ability.kind) or requires_somatic_or_material(ability.id, ability.kind)):
            return False
        eligible: list[Unit] = []
        for watcher in sorted(self.units.values(), key=lambda u: u.id):
            if (
                watcher.controller != "player" or watcher.controller == caster.controller
                or incapacitated(watcher) or not watcher.reaction_available
                or "slowed" in watcher.conditions
                or not any(getattr(watcher, f"spell_slots_{r}", 0) > 0 for r in (3, 4, 5, 6, 7, 8, 9))
                or "counterspell" not in watcher.granted_abilities
            ):
                continue
            dist = min(
                chebyshev_distance(c1, c2)
                for c1 in watcher.occupied_cells()
                for c2 in caster.occupied_cells()
            )
            if dist > 12:
                continue
            if not observer_can_see(watcher, caster, self.units.values(), botanical_context=self.botanical_context):
                continue
            eligible.append(watcher)
        for watcher in eligible:
            if not use(
                watcher,
                "counterspell",
                "Counterspell",
                f"{caster.name} is casting {ability.label}! Spend your Reaction and a Level 3 slot to cast Counterspell?",
            ):
                continue
            watcher.reaction_available = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(watcher, "Reaction")
            from srd.epic_boons import spend_cast_spell_slot
            for _r in (3, 4, 5, 6, 7, 8, 9):
                if getattr(watcher, f"spell_slots_{_r}", 0) > 0:
                    spend_cast_spell_slot(
                        watcher, _r, self.rng,
                        log_fn=lambda msg, _w=watcher: self._push_log("buff", actor=_w.name, text=msg),
                    )
                    break
            dc = unit_spell_save_dc(watcher, "counterspell")
            dice = Dice(self.rng)
            save = resolve_save(dice, target=caster, score=caster.constitution, dc=dc, ability="CON",
                                source=watcher, units=self.units.values())
            if not save.success:
                self._push_log(
                    "spell", actor=watcher.name, target=caster.name, attack_name="Counterspell",
                    text=f"{watcher.name} casts Counterspell! {caster.name} fails CON save ({save.total} vs DC {dc}) — {ability.label} dissipates with no effect!",
                )
                return True
            self._push_log(
                "check", actor=watcher.name, target=caster.name, attack_name="Counterspell",
                text=f"{watcher.name} casts Counterspell, but {caster.name} succeeds on CON save ({save.total} vs DC {dc})!",
            )
        return False

    def _resolve_slow(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a center point within 120 feet for Slow.")
        cells = cube_cells((aim.x, aim.y), 8, self.grid)
        cell_set = set(cells)
        candidates = [
            u for u in self.units.values()
            if u.hp > 0 and not u.dead and u.controller != "scenery"
            and u.controller != caster.controller
            and cell_set & set(u.occupied_cells())
        ][:6]
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        self._begin_concentration(caster, ability, [])
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        affected: list[Unit] = []
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} warps time around enemies with {ability.label}.",
        )
        for target in candidates:
            save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                                source=caster, units=self.units.values())
            if not save.success:
                self._add_status(caster, target, "slow", ["slowed"], rounds=ability.duration_rounds)
                target.reaction_available = False
                affected.append(target)
                self._push_log(
                    "save", actor=caster.name, target=target.name, attack_name=ability.label,
                    text=f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Slowed!",
                )
            else:
                self._push_log(
                    "check", actor=target.name, attack_name=ability.label,
                    text=f"{target.name} resists Slow ({save.total} vs DC {dc}).",
                )
        caster.concentration_target_ids = [u.id for u in affected]
        self._queue_ability_playback(
            caster, affected[0] if affected else caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="slow",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells],
            ),
            target_ids=[u.id for u in affected],
        )
        return self.to_state()

    def _resolve_dispel_magic(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        from game_spells_l4_l6.programmed_illusion import redirect_dispel
        if (redirected := redirect_dispel(self, caster, ability, target)) is not None:
            return redirected
        self._spend_cast(caster, ability)
        removed: list[str] = []
        from game_spells_l4_l6.magic_jar import dispel_owner, try_dispel
        jar = dispel_owner(self, target)
        if jar is not None and try_dispel(self, caster, jar, ability.slot_level):
            removed.append("magic_jar")
        # 1. Remove ongoing <= L3 status_sources on target.
        for src in list(target.status_sources):
            sp = str(src.get("spell", ""))
            if sp and sp not in {"grapple", "prone", "dodge", "hide", "magic_jar"}:
                if sp == "haste" and "hasted" in target.conditions:
                    remove_status(target, spell=sp)
                    self._apply_haste_lethargy(target)
                else:
                    remove_status(target, spell=sp)
                removed.append(sp)
        # 2. Remove remaining dispellable spell conditions on target.
        for cond in list(target.conditions):
            if cond in DISPELLABLE_STATUS_CONDITIONS:
                target.conditions = [c for c in target.conditions if c != cond]
                target.timed_conditions.pop(cond, None)
                if cond == "hasted":
                    self._apply_haste_lethargy(target)
                removed.append(cond)
        # 3. End target's <= L3 Concentration and dispellable non-concentration areas (e.g., Grease, Daylight).
        if target.concentrating_ability:
            conc_ab = get_ability(target.concentrating_ability) if target.concentrating_ability in self._all_ability_ids() else None
            # Forcecage (p. 134) and Antimagic Field (p. 109) cannot be dispelled by Dispel Magic.
            immune_conc = any(
                a.ability_id == target.concentrating_ability and a.meta.get("immune_to_dispel")
                for a in target.area_effects
            )
            if not immune_conc and (conc_ab is None or conc_ab.slot_level <= max(3, ability.slot_level)):
                removed.append(target.concentrating_ability)
                self._end_concentration(target.id)
        before_areas = len(target.area_effects)
        target.area_effects = [
            a for a in target.area_effects
            if a.ability_id not in DISPELLABLE_AREA_SPELLS or a.meta.get("immune_to_dispel")
        ]
        # Prismatic Wall Layer 7 (Violet, p. 155) is destroyed by Dispel Magic when outermost.
        for a in list(target.area_effects):
            if a.ability_id == "prismatic_wall" and a.meta.get("layers") == [7]:
                from game_spells_l7_l9.l9_spells import counter_prismatic_wall_layer
                ok, msg = counter_prismatic_wall_layer(self, a, "dispel_magic")
                if ok:
                    removed.append("prismatic_wall_violet")
                    self._push_log("spell", actor=caster.name, attack_name=ability.label, text=msg)
        if len(target.area_effects) < before_areas:
            removed.append("magical_area")
        self._disarm()
        self.show_deployment_zone = False
        self._sync_spirit_guardians_slow()
        self._refresh_area_projection()
        unique_removed = list(dict.fromkeys(removed))
        summary = (
            f"{caster.name} casts Dispel Magic on {target.name}, ending: " + ", ".join(r.replace("_", " ").title() for r in unique_removed) + "."
            if unique_removed
            else f"{caster.name} casts Dispel Magic on {target.name}, but no active spell effects are present."
        )
        self._push_log("spell", actor=caster.name, target=target.name, attack_name=ability.label, text=summary)
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="dispel_magic",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _all_ability_ids(self: GameSession):
        from srd.abilities import ABILITIES
        return ABILITIES

    def _resolve_vampiric_touch(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        is_recast = ability.id == "vampiric_touch_strike"
        if is_recast:
            if caster.concentrating_ability != "vampiric_touch":
                raise ValueError("Vampiric Touch is not active.")
            rank = int((caster.spell_modifiers.get("vampiric_touch") or {}).get("slot_level", 3))
        else:
            rank = max(3, ability.slot_level)
            self._begin_concentration(caster, ability, [caster])
            caster.spell_modifiers["vampiric_touch"] = {"slot_level": rank}
        hp_before = target.hp
        state = self._resolve_spell_attack(
            caster, ability, target,
            damage_dice=3 + max(0, rank - 3),
            damage_die=6,
            damage_type="necrotic",
            damage_modifier=0,
            melee=True,
        )
        dealt = max(0, hp_before - target.hp)
        if dealt > 0 and "healing_blocked" not in caster.conditions and caster.hp > 0:
            drain_heal = dealt // 2
            if drain_heal > 0:
                actual = min(drain_heal, max(0, caster.hp_max - caster.hp))
                if actual > 0:
                    caster.hp += actual
                    self._push_log(
                        "heal", actor=caster.name, target=caster.name, heal=actual, attack_name="Vampiric Touch",
                        text=f"Vampiric Touch siphons {actual} Hit Points to {caster.name} ({caster.hp}/{caster.hp_max}).",
                    )
                    return self.to_state()
        return state

    def _resolve_beacon_of_hope(self: GameSession, caster: Unit, ability) -> GameState:
        origin = (caster.position.x, caster.position.y)
        allies = [
            u for u in self.units.values()
            if u.controller == caster.controller and not u.dead and u.hp >= 0
            and chebyshev_distance(origin, (u.position.x, u.position.y)) <= 6
        ]
        self._begin_concentration(caster, ability, allies)
        self._spend_cast(caster, ability)
        for ally in allies:
            self._add_status(caster, ally, "beacon_of_hope", ["beacon_of_hope"], rounds=ability.duration_rounds)
        self._disarm()
        self.show_deployment_zone = False
        names = ", ".join(u.name for u in allies)
        self._push_log(
            "buff", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} raises Beacon of Hope ({names}): Advantage on WIS & Death saves, maximum HP from healing.",
        )
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="beacon_of_hope",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=caster.position.x, y=caster.position.y),
            ),
            target_ids=[u.id for u in allies],
        )
        return self.to_state()

    def _resolve_protection_from_energy(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        choice, _ = choose(
            caster, "protection_from_energy", "Protection from Energy",
            f"Choose a damage type for {target.name} to resist (Skip cancels before spending).",
            [DecisionOption(id=kind, label=kind.title()) for kind in PROTECTION_ENERGY_TYPES],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        dmg_type = choice if choice in PROTECTION_ENERGY_TYPES else "fire"
        self._begin_concentration(caster, ability, [target])
        self._spend_cast(caster, ability)
        self._add_status(caster, target, "protection_from_energy", ["protection_from_energy"], rounds=ability.duration_rounds)
        target.spell_modifiers["protection_from_energy"] = {"damage_type": dmg_type}
        self._disarm()
        self.show_deployment_zone = False
        self._push_log(
            "buff", actor=caster.name, target=target.name, attack_name=ability.label,
            text=f"{caster.name} casts Protection from Energy ({dmg_type.title()} Resistance) on {target.name}.",
        )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="protection_from_energy",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_daylight(self: GameSession, caster: Unit, ability, aim: Vec2 | None) -> GameState:
        if aim is None:
            raise ValueError("Choose a point within 60 feet for Daylight.")
        cells = sphere_cells((aim.x, aim.y), min(12, max(self.grid.width, self.grid.height)), self.grid)
        tile_set = set(cells)
        self._spend_cast(caster, ability)
        # Dispel any overlapping Darkness spells of level <= 3 (SRD p. 122).
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id == "darkness" and tile_set & {(t.x, t.y) for t in area.tiles}:
                    self._end_concentration(source.id)
                    self._push_log(
                        "spell", actor=caster.name, attack_name=ability.label,
                        text=f"Daylight dispels {source.name}'s Darkness!",
                    )
        area = AreaEffect(
            id=f"daylight:{caster.id}",
            ability_id="daylight",
            source_id=caster.id,
            slot_level=max(3, ability.slot_level),
            origin=aim,
            tiles=[Vec2(x=x, y=y) for x, y in cells],
            rounds_left=ability.duration_rounds,
            meta={"non_concentration": True, "bright_light": True},
        )
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != "daylight"] + [area]
        self._disarm()
        self.show_deployment_zone = False
        self._refresh_area_projection()
        self._push_log(
            "spell", actor=caster.name, attack_name=ability.label,
            text=f"{caster.name} casts Daylight: brilliant sunlight floods the battlefield.",
        )
        self._queue_ability_playback(
            caster, caster, ability=ability, outcome="hit",
            impact=ImpactSpec(
                style="buff", asset="daylight",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim, tiles=[Vec2(x=x, y=y) for x, y in cells[:25]],
            ),
            target_ids=[],
        )
        return self.to_state()

    def _resolve_bestow_curse(self: GameSession, caster: Unit, ability, target: Unit) -> GameState:
        choice, _ = choose(
            caster, "bestow_curse", "Bestow Curse",
            f"Choose a curse to inflict on {target.name} (Skip cancels before spending).",
            [DecisionOption(id=key, label=label) for key, label in BESTOW_CURSE_MODES],
        )
        if choice == "skip":
            self._disarm()
            return self.to_state()
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS",
                            source=caster, units=self.units.values())
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        if not save.success:
            self._begin_concentration(caster, ability, [target])
            self._add_status(caster, target, "bestow_curse", ["bestow_curse"], rounds=ability.duration_rounds)
            curse_meta = {"mode": choice, "caster": caster.id}
            if choice.startswith("ability_"):
                curse_meta["ability"] = choice.removeprefix("ability_")
            target.spell_modifiers["bestow_curse"] = curse_meta
            label = dict(BESTOW_CURSE_MODES).get(choice, choice)
            self._push_log(
                "save", actor=caster.name, target=target.name, attack_name=ability.label,
                text=f"{caster.name} casts Bestow Curse: {target.name} fails WIS save ({save.total} vs DC {dc}) — {label}!",
            )
        else:
            self._push_log(
                "check", actor=target.name, attack_name=ability.label,
                text=f"{target.name} resists Bestow Curse ({save.total} vs DC {dc}).",
            )
        self._queue_ability_playback(
            caster, target, ability=ability, outcome="miss" if save.success else "hit",
            impact=ImpactSpec(
                style="buff", asset="bestow_curse",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=Vec2(x=target.position.x, y=target.position.y),
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Turn start / turn end / movement lifecycle hooks for C5 L3 spells
    # ------------------------------------------------------------------

    def _c5_l3_turn_start(self: GameSession, unit: Unit) -> None:
        """Apply start-of-turn C5 L3 triggers (Haste action, Sleet Storm, Stinking Cloud, Bestow Curse, Spirit Guardians reset)."""
        # Reset Spirit Guardians once-per-turn hit ledger at the start of every turn.
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "spirit_guardians":
                    area.meta["hit_this_turn"] = []
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            return
        # Haste extra Action (SRD p. 139).
        if "hasted" in unit.conditions and not incapacitated(unit):
            unit.extra_action = True
            unit.spell_modifiers["haste"] = {"action_ready": True}
        # Slow prevents Reactions (SRD p. 163).
        if "slowed" in unit.conditions:
            unit.reaction_available = False
        # Haste lethargy: clear Action/Bonus/Move at turn start (clears at end of this turn).
        if "haste_lethargic" in unit.conditions:
            unit.action_available = False
            unit.bonus_available = False
            unit.extra_action = False
            unit.movement_remaining = 0
        # Sleet Storm & Stinking Cloud start-of-turn saves.
        u_cells = set(unit.occupied_cells())
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if not (u_cells & {(t.x, t.y) for t in area.tiles}):
                    continue
                if area.ability_id == "sleet_storm":
                    self._trigger_sleet_storm_save(unit, src)
                elif area.ability_id == "stinking_cloud":
                    self._trigger_stinking_cloud_save(unit, src)
        # Bestow Curse 'action' mode: WIS save at start of turn or forced Dodge (SRD p. 112).
        curse_meta = unit.spell_modifiers.get("bestow_curse") or {}
        if "bestow_curse" in unit.conditions and curse_meta.get("mode") == "action":
            caster = self.units.get(str(curse_meta.get("caster", "")))
            if caster is not None and not caster.dead:
                dc = unit_spell_save_dc(caster, "bestow_curse")
                dice = Dice(self.rng)
                save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                    source=caster, units=self.units.values())
                if not save.success:
                    unit.action_available = False
                    if "dodge" not in unit.conditions:
                        unit.conditions.append("dodge")
                    self._push_log(
                        "save", actor=caster.name, target=unit.name, attack_name="Bestow Curse",
                        text=f"Bestow Curse: {unit.name} fails WIS save ({save.total} vs DC {dc}) and is forced to take the Dodge action!",
                    )
        self._sync_spirit_guardians_slow()

    def _c5_l3_turn_end(self: GameSession, unit: Unit) -> None:
        """Apply end-of-turn C5 L3 triggers (Haste lethargy end, Stinking Cloud end, Spirit Guardians end-turn save, Slow retry)."""
        if unit.dead or unit.controller == "scenery":
            return
        # Clear Haste lethargy after the skipped turn ends (SRD p. 139).
        if "haste_lethargic" in unit.conditions:
            unit.conditions = [c for c in unit.conditions if c != "haste_lethargic"]
            self._push_log("buff", actor=unit.name, text=f"{unit.name} recovers from Haste lethargy.")
        # Clear Stinking Cloud 1-turn nausea at end of turn (SRD p. 165).
        if "stinking_cloud_poisoned" in unit.conditions:
            remove_status(unit, spell="stinking_cloud")
            unit.conditions = [c for c in unit.conditions if c != "stinking_cloud_poisoned"]
        # Spirit Guardians end-of-turn save for enemies ending inside (SRD p. 165).
        if unit.hp > 0:
            for src in list(self.units.values()):
                if src.controller == unit.controller or src.hp <= 0 or src.dead:
                    continue
                for area in list(src.area_effects):
                    if area.ability_id == "spirit_guardians":
                        self._trigger_spirit_guardians_area(src, area, only_unit=unit)
        # Slow end-of-turn WIS retry (SRD p. 163).
        if unit.hp > 0 and "slowed" in unit.conditions:
            src_entry = next((e for e in unit.status_sources if e.get("spell") == "slow"), None)
            caster = self.units.get(str(src_entry.get("source", ""))) if src_entry else None
            if caster is not None and not caster.dead:
                dc = unit_spell_save_dc(caster, "slow")
                dice = Dice(self.rng)
                save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                                    source=caster, units=self.units.values())
                if save.success:
                    remove_status(unit, spell="slow")
                    unit.conditions = [c for c in unit.conditions if c != "slowed"]
                    self._push_log(
                        "buff", actor=unit.name, attack_name="Slow",
                        text=f"{unit.name} succeeds on WIS save ({save.total} vs DC {dc}) and shakes off Slow!",
                    )
        # Reset Spirit Guardians once-per-turn ledger at turn end as well.
        for src in self.units.values():
            for area in src.area_effects:
                if area.ability_id == "spirit_guardians":
                    area.meta["hit_this_turn"] = []

    def _c5_l3_on_unit_moved(self: GameSession, unit: Unit) -> None:
        """Called when a unit settles onto a tile: update Spirit Guardians & trigger Sleet Storm entry."""
        self._sync_spirit_guardians_aura(unit)
        u_cells = set(unit.occupied_cells())
        for src in list(self.units.values()):
            for area in list(src.area_effects):
                if area.ability_id == "sleet_storm" and (u_cells & {(t.x, t.y) for t in area.tiles}):
                    key = f"sleet_storm:{src.id}"
                    if key not in unit.mastery_used:
                        unit.mastery_used.append(key)
                        self._trigger_sleet_storm_save(unit, src)


def Vec3_at(x: int, y: int):
    from models import Vec3
    return Vec3(x=x, y=y, z=0)
