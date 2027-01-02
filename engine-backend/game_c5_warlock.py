"""Combat & tactical mixin for SRD 5.2 Warlock, Fiend Patron & 6 new spells (L1–L12).

Canonical source: Classes → Warlock (pp. 70–76), Spell Descriptions:
Eldritch Blast (p. 127), Hellish Rebuke (p. 140), Hex (p. 140),
Phantasmal Force (pp. 151–152), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from combat import attack_roll_preview, effective_ac, facing_toward, overshoot_tile
from models import CombatTargetResult, DecisionOption, GameState, ImpactSpec, ProjectileSpec, Unit, Vec2
from srd.abilities import get_ability, unit_spell_attack_bonus, unit_spell_save_dc
from srd.c5_species import consume_species_free_cast, species_free_cast_available
from srd.c5_warlock import (
    FIENDISH_RESILIENCE_TYPES,
    PACT_BLADE_DAMAGE_TYPES,
    WARLOCK_ALL_ACTIVE_IDS,
    agonizing_blast_bonus,
    apply_pact_blade_to_unit,
    consume_warlock_free_cast,
    eldritch_blast_beams,
    fiendish_resilience_type,
    has_invocation,
    is_warlock,
    magical_cunning_regain_count,
    pact_blade_active,
    pact_slot_profile,
)
from srd.dice import Dice, ability_modifier
from srd.feature_rules import incapacitated, is_subclass
from srd.grapple import distance as fp_dist
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession

HEX_ABILITIES: tuple[tuple[str, str], ...] = (
    ("STR", "Strength checks"),
    ("DEX", "Dexterity checks"),
    ("CON", "Constitution checks"),
    ("INT", "Intelligence checks"),
    ("WIS", "Wisdom checks"),
    ("CHA", "Charisma checks"),
)


class C5WarlockMixin:
    """Resolves Warlock features, Eldritch Invocations, Fiend Patron & the 6 new spells."""

    def _resolve_c5_warlock_ability(
        self: GameSession,
        caster: Unit,
        ability,
        target_id: str | None = None,
        target_ids: list[str] | None = None,
    ) -> GameState | None:
        from game_ability_dispatch import dispatch_c5_warlock_ability

        return dispatch_c5_warlock_ability(
            self, caster, ability, target_id=target_id, target_ids=target_ids
        )

    # ------------------------------------------------------------------
    # Eldritch Blast (p. 127) + Agonizing Blast + Repelling Blast + Hex
    # ------------------------------------------------------------------

    def _resolve_eldritch_blast(
        self: GameSession,
        caster: Unit,
        ability,
        *,
        target_id: str | None = None,
        target_ids: list[str] | None = None,
    ) -> GameState:
        beams = eldritch_blast_beams(caster.class_level)
        raw_ids = list(target_ids or ([target_id] if target_id else []))
        if not raw_ids:
            raise ValueError("Choose at least one target for Eldritch Blast.")
        # If player clicked one target, fire all beams at that target; otherwise cycle/pad up to beam count.
        chosen_ids = (raw_ids * beams)[:beams] if len(raw_ids) == 1 else raw_ids[:beams]
        targets = [self.units.get(uid) for uid in chosen_ids]
        if any(t is None or t.hp <= 0 for t in targets):
            raise ValueError("Choose living hostile targets within range.")
        self._consume_action(caster, magic=True)
        if hasattr(self, "_arm_blink_steps"):
            self._arm_blink_steps(caster, auto_prompt=True)
        self._status_break_invisibility(caster)
        self._end_hide_if_any(caster, "Verbal spell")

        spell_bonus = unit_spell_attack_bonus(caster, "eldritch_blast")
        ag_bonus = agonizing_blast_bonus(caster, "eldritch_blast")
        repel = is_warlock(caster) and has_invocation(caster, "repelling_blast")

        first = targets[0]
        assert first is not None
        caster.facing = facing_toward(
            (caster.position.x, caster.position.y),
            (first.position.x, first.position.y),
        )

        from combat import resolve_unit_attack
        from srd.abilities import ability_has_ranged_disadvantage
        from srd.epic_boons import irresistible_offense_ability, irresistible_offense_nat20_bonus

        results: list[CombatTargetResult] = []
        any_hit = False
        total_dmg = 0
        dice = Dice(self.rng)
        for idx, victim in enumerate(targets):
            assert victim is not None
            if victim.hp <= 0:
                continue
            atk = resolve_unit_attack(
                caster,
                victim,
                dice,
                self.units.values(),
                extra_disadvantage=ability_has_ranged_disadvantage(
                    caster, ability, self.units.values(), botanical_context=self.botanical_context
                ),
                attack_kind="ranged_spell",
                attack_bonus=spell_bonus,
                damage_dice=1,
                damage_die=10,
                damage_modifier=ag_bonus,
                botanical_context=self.botanical_context,
            )
            ac = atk.target_ac
            if atk.outcome == "hit":
                any_hit = True
                crit = atk.critical
                raw = atk.damage
                boon_txt = ""
                if atk.d20 == 20:
                    extra_boon = irresistible_offense_nat20_bonus(caster)
                    if extra_boon > 0:
                        boon_txt = f" (incl. +{extra_boon} Overwhelming Strike {irresistible_offense_ability(caster).title()})"
                dealt = self._hurt(victim, max(1, raw), dice, damage_type="force", source=caster, critical=crit)
                total_dmg += dealt
                hex_dmg = self._warlock_apply_hex_bonus_damage(caster, victim, dice=dice, critical=crit)
                total_dmg += hex_dmg
                pushed = 0
                if repel and victim.hp > 0 and victim.size in {"tiny", "small", "medium", "large"}:
                    pushed = self._warlock_push_away(caster, victim, squares=2)
                push_txt = f" and pushes {pushed} ft" if pushed else ""
                hex_txt = f" (+{hex_dmg} Hex necrotic)" if hex_dmg else ""
                self._push_log(
                    "spell",
                    actor=caster.name,
                    text=f"{caster.name}'s Eldritch Blast beam #{idx + 1} hits {victim.name} ({atk.d20_total} vs AC {ac}) for {dealt} force{boon_txt}{hex_txt}{push_txt}.",
                )
                results.append(
                    CombatTargetResult(
                        unit_id=victim.id,
                        damage=dealt + hex_dmg,
                        damage_type="force",
                        outcome="hit",
                        critical=crit,
                        downed=victim.hp <= 0,
                    )
                )
            else:
                self._push_log(
                    "spell",
                    actor=caster.name,
                    text=f"{caster.name}'s Eldritch Blast beam #{idx + 1} misses {victim.name} ({atk.d20_total} vs AC {ac}).",
                )
                results.append(
                    CombatTargetResult(
                        unit_id=victim.id,
                        damage=0,
                        damage_type="force",
                        outcome="miss",
                        downed=victim.hp <= 0,
                    )
                )

        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=first.position.x, y=first.position.y)
        miss_xy = overshoot_tile((origin.x, origin.y), (dest.x, dest.y))
        self._disarm()
        self._queue_ability_playback(
            caster,
            first,
            ability=ability,
            outcome="hit" if any_hit else "miss",
            damage=total_dmg,
            damage_type="force",
            projectile=ProjectileSpec(
                style="orb",
                asset="mage_bolt",
                origin=origin,
                target=dest,
                facing=caster.facing,
                miss_end=Vec2(x=miss_xy[0], y=miss_xy[1]),
            ),
            target_ids=[t.id for t in targets if t is not None],
            target_results=results,
        )
        if any_hit and hasattr(self, "_tier4_offer_hurl_through_hell"):
            hit_victim = next((t for t, r in zip(targets, results) if t is not None and r.outcome == "hit" and t.hp > 0), None)
            if hit_victim is not None:
                self._tier4_offer_hurl_through_hell(caster, hit_victim)
        return self.to_state()

    def _warlock_push_away(self: GameSession, caster: Unit, target: Unit, *, squares: int = 2) -> int:
        dx = max(-1, min(1, target.position.x - caster.position.x))
        dy = max(-1, min(1, target.position.y - caster.position.y))
        if dx == 0 and dy == 0:
            dy = -1
        occupied = {
            cell for u in self.units.values()
            if u.id != target.id and u.hp > 0
            for cell in u.occupied_cells()
        }
        moved = 0
        for _ in range(squares):
            nx, ny = target.position.x + dx, target.position.y + dy
            cells = [(nx + ox, ny + oy) for oy in range(target.footprint_h) for ox in range(target.footprint_w)]
            if all(self.grid.is_walkable(cx, cy, occupied) for cx, cy in cells):
                target.position.x, target.position.y = nx, ny
                moved += 5
            else:
                break
        return moved

    # ------------------------------------------------------------------
    # Hex (p. 140) & Transfer Hex
    # ------------------------------------------------------------------

    def _resolve_hex(self: GameSession, caster: Unit, ability, *, target_id: str | None = None) -> GameState:
        target = self.units.get(target_id or "")
        if target is None or target.hp <= 0 or target.controller == caster.controller:
            raise ValueError("Choose a visible hostile target for Hex.")
        if fp_dist(caster, target) > 18:
            raise ValueError("Target is beyond Hex's 90-foot range.")
        self._offer_decision(
            caster,
            "Hex — Choose Cursed Ability",
            f"Choose which ability checks {target.name} has Disadvantage on while Hexed:",
            kind="hex_ability",
            options=[DecisionOption(id=code, label=label) for code, label in HEX_ABILITIES],
            data={"target_id": target.id, "slot_level": getattr(ability, "paid_slot_level", None) or ability.slot_level},
        )
        return self.to_state()

    def _decide_hex_ability(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        target = self.units.get(data["target_id"])
        if target is None or target.hp <= 0:
            return self.to_state()
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        from game_c5_scrolls import _ScrollFizzled
        from srd.c5_scrolls import active_scroll_override
        scroll_meta = active_scroll_override(caster, "hex")
        if scroll_meta is not None:
            try:
                self._commit_scroll_if_active(caster, get_ability("hex"))
            except _ScrollFizzled:
                return self.to_state()
            rank = int(scroll_meta.get("level", 1) or 1)
            self._clear_active_scroll(caster)
        else:
            from srd.c5_slots import available_ranks
            req = int(data.get("slot_level") or 1)
            ranks = available_ranks(caster, 1, ability_id="hex")
            if not ranks:
                raise ValueError("No spell slots remaining for Hex.")
            rank = req if req in ranks else ranks[0]
            setattr(caster, f"spell_slots_{rank}", getattr(caster, f"spell_slots_{rank}") - 1)
            self._spell_slot_turn.record(caster.id, rank)
        caster.bonus_available = False
        caster.leveled_spell_this_turn = True
        self._end_concentration(caster.id)
        duration = 600 if rank == 1 else (2400 if rank == 2 else (4800 if rank <= 4 else 14400))
        caster.concentrating_ability = "hex"
        caster.concentration_rounds_left = duration
        caster.concentration_target_ids = [target.id]
        caster.spell_modifiers["hex"] = {"ability": option.id, "slot": rank}
        remove_status(target, spell="hex", source=caster.id)
        target.status_sources.append({
            "spell": "hex",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["hexed"],
            "rounds": duration,
            "concentration": True,
            "slot": rank,
        })
        target.spell_modifiers["hexed"] = {"ability": option.id, "caster": caster.id}
        sync_status(target)
        if "transfer_hex" not in caster.granted_abilities:
            caster.granted_abilities = [*caster.granted_abilities, "transfer_hex"]
        self._disarm()
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} casts Hex (L{rank}) on {target.name} (+1d6 Necrotic on hits; Disadvantage on {option.id} checks).",
        )
        return self.to_state()

    def _resolve_transfer_hex(self: GameSession, caster: Unit, *, target_id: str | None = None) -> GameState:
        if caster.concentrating_ability != "hex":
            raise ValueError("Hex is not active.")
        if caster.concentration_target_ids:
            raise ValueError("Current Hex target is still standing.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        target = self.units.get(target_id or "")
        if target is None or target.hp <= 0 or target.controller == caster.controller:
            raise ValueError("Choose a visible hostile target within 90 feet.")
        if fp_dist(caster, target) > 18:
            raise ValueError("Target is beyond 90 feet.")
        caster.bonus_available = False
        hex_meta = caster.spell_modifiers.get("hex") or {"ability": "STR", "slot": 1}
        caster.concentration_target_ids = [target.id]
        remove_status(target, spell="hex", source=caster.id)
        target.status_sources.append({
            "spell": "hex",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["hexed"],
            "rounds": max(1, caster.concentration_rounds_left),
            "concentration": True,
            "slot": int(hex_meta.get("slot", 1)),
        })
        target.spell_modifiers["hexed"] = {"ability": hex_meta.get("ability", "STR"), "caster": caster.id}
        sync_status(target)
        self._push_log("spell", actor=caster.name, text=f"{caster.name} transfers Hex to {target.name}.")
        return self.to_state()

    def _warlock_apply_hex_bonus_damage(self: GameSession, attacker: Unit, target: Unit, *, dice: Dice | None = None, critical: bool = False) -> int:
        if attacker.concentrating_ability != "hex" or target.id not in attacker.concentration_target_ids:
            return 0
        if target.hp <= 0:
            return 0
        roll_dice = dice or Dice(self.rng)
        dice_cnt = 2 if critical else 1
        raw = roll_dice.roll(dice_cnt, 6)
        return self._hurt(target, raw, roll_dice, damage_type="necrotic", source=attacker, critical=critical)

    # ------------------------------------------------------------------
    # Hellish Rebuke Reaction (p. 140) — Warlock + Infernal Tiefling L3
    # ------------------------------------------------------------------

    def _hellish_rebuke_slots(self: GameSession, victim: Unit) -> list[int | str]:
        if (
            victim.controller != "player"
            or victim.hp <= 0
            or not victim.reaction_available
            or incapacitated(victim)
            or "hellish_rebuke" not in victim.granted_abilities
        ):
            return []
        opts: list[int | str] = []
        if species_free_cast_available(victim, "hellish_rebuke"):
            opts.append("free")
        if victim.id not in self._spell_slot_turn.paid_casts:
            for r in range(1, 10):
                if getattr(victim, f"spell_slots_{r}", 0) > 0:
                    opts.append(r)
        return opts

    def _warlock_offer_hellish_rebuke(self: GameSession, victim: Unit, attacker: Unit | None, amount: int) -> None:
        if amount <= 0 or attacker is None or attacker.id == victim.id or attacker.hp <= 0:
            return
        if self.pending_decision is not None:
            return
        if fp_dist(victim, attacker) > 12:
            return
        if not observer_can_see(victim, attacker, list(self.units.values()), botanical_context=self.botanical_context):
            return
        slots = self._hellish_rebuke_slots(victim)
        if not slots:
            return
        dc = unit_spell_save_dc(victim, "hellish_rebuke")
        self._offer_decision(
            victim,
            "Hellish Rebuke",
            f"{attacker.name} damaged {victim.name}. Cast Hellish Rebuke (Reaction, DEX DC {dc}, green flames)?",
            kind="hellish_rebuke",
            options=[
                DecisionOption(id="use_free", label="Infernal Legacy free cast (2d10 Fire)")
                if s == "free"
                else DecisionOption(id=f"use_{s}", label=f"Level-{s} slot ({1 + int(s)}d10 Fire)")
                for s in slots
            ],
            data={"attacker_id": attacker.id, "dc": dc},
        )

    def _decide_hellish_rebuke(self: GameSession, victim: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or not victim.reaction_available:
            return self.to_state()
        attacker = self.units.get(data["attacker_id"])
        if attacker is None or attacker.hp <= 0:
            return self.to_state()
        if option.id == "use_free":
            if not consume_species_free_cast(victim, "hellish_rebuke"):
                return self.to_state()
            rank = 1
        else:
            rank = int(option.id.rsplit("_", 1)[1])
            if getattr(victim, f"spell_slots_{rank}", 0) <= 0:
                return self.to_state()
            from srd.epic_boons import spend_cast_spell_slot
            recalled = spend_cast_spell_slot(
                victim, rank, self.rng,
                log_fn=lambda msg: self._push_log("buff", actor=victim.name, text=msg),
            )
            if not recalled:
                self._spell_slot_turn.record(victim.id, rank)
        victim.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(victim, "Reaction")
        dc = int(data["dc"])
        dice_n = 1 + rank
        dice = Dice(self.rng)
        raw = dice.roll(dice_n, 10)
        save = resolve_save(
            dice,
            target=attacker,
            score=attacker.dexterity,
            dc=dc,
            ability="DEX",
            source=victim,
            units=list(self.units.values()),
            botanical_context=self.botanical_context,
        )
        dmg = raw // 2 if save.success else raw
        if hasattr(self, "_l6_12_save_damage"):
            dmg = self._l6_12_save_damage(
                attacker,
                raw,
                save_ability="DEX",
                save_succeeded=save.success,
                half_on_save=True,
                caster=victim,
            )
        dealt = self._hurt(attacker, dmg, dice, damage_type="fire", source=victim)
        self._push_log(
            "spell",
            actor=victim.name,
            text=f"{victim.name} reacts with Hellish Rebuke (L{rank}, DEX DC {dc}) against {attacker.name} for {dealt} fire damage!",
        )
        self._queue_ability_playback(
            victim,
            attacker,
            ability=get_ability("hellish_rebuke"),
            outcome="hit" if dealt > 0 else "miss",
            damage=dealt,
            damage_type="fire",
            impact=ImpactSpec(
                style="column",
                asset="hellish_rebuke",
                origin=Vec2(x=victim.position.x, y=victim.position.y),
                target=Vec2(x=attacker.position.x, y=attacker.position.y),
                tiles=[Vec2(x=attacker.position.x, y=attacker.position.y)],
            ),
            save_ability="DEX",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Phantasmal Force (L2, pp. 151–152)
    # ------------------------------------------------------------------

    def _resolve_phantasmal_force(self: GameSession, caster: Unit, ability, *, target_id: str | None = None) -> GameState:
        target = self.units.get(target_id or "")
        if target is None or target.hp <= 0 or target.controller == caster.controller:
            raise ValueError("Choose a visible hostile creature within 60 feet.")
        if fp_dist(caster, target) > 12:
            raise ValueError("Target is beyond 60 feet.")
        self._consume_action(caster, magic=True)
        rank = self._spend_slot_for_ability(caster, ability)
        self._status_break_invisibility(caster)
        dc = unit_spell_save_dc(caster, "phantasmal_force")
        dice = Dice(self.rng)
        save = resolve_save(
            dice,
            target=target,
            score=target.intelligence,
            dc=dc,
            ability="INT",
            source=caster,
            units=list(self.units.values()),
            botanical_context=self.botanical_context,
        )
        self._disarm()
        if save.success:
            self._push_log("save", actor=caster.name, text=f"{target.name} sees through {caster.name}'s Phantasmal Force (INT DC {dc}).")
            return self.to_state()
        self._end_concentration(caster.id)
        caster.concentrating_ability = "phantasmal_force"
        caster.concentration_rounds_left = 10
        caster.concentration_target_ids = [target.id]
        oc_faces = (
            self._tier4_apply_overchannel(caster, ability, dice, dice_count=2, die_sides=8, slot_level=rank)
            if hasattr(self, "_tier4_apply_overchannel")
            else None
        )
        raw = sum(oc_faces) if oc_faces is not None else dice.roll(2, 8)
        dealt = self._hurt(target, raw, dice, damage_type="psychic", source=caster)
        remove_status(target, spell="phantasmal_force", source=caster.id)
        target.status_sources.append({
            "spell": "phantasmal_force",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["phantasmal_force"],
            "rounds": 10,
            "concentration": True,
            "slot": rank,
        })
        sync_status(target)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name}'s Phantasmal Force grips {target.name}'s mind (INT DC {dc} failed) for {dealt} psychic damage (2d8/turn).",
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=dealt,
            damage_type="psychic",
            save_ability="INT",
            save_dc=dc,
            save_success=False,
        )
        return self.to_state()

    def _warlock_tick_phantasmal_force(self: GameSession, caster: Unit) -> None:
        """Phantasmal Force (p. 152): deals 2d8 Psychic on caster's turns while active."""
        if caster.concentrating_ability != "phantasmal_force":
            return
        dice = Dice(self.rng)
        for tid in list(caster.concentration_target_ids):
            victim = self.units.get(tid)
            if victim is None or victim.hp <= 0 or "phantasmal_force" not in victim.conditions:
                continue
            raw = dice.roll(2, 8)
            dealt = self._hurt(victim, raw, dice, damage_type="psychic", source=caster)
            self._push_log("damage", actor=caster.name, text=f"Phantasmal Force torments {victim.name} for {dealt} psychic damage.")

    # ------------------------------------------------------------------
    # Warlock active features: Magical Cunning, Pact of the Blade, Fiendish Resilience
    # ------------------------------------------------------------------

    def _resolve_magical_cunning(self: GameSession, caster: Unit) -> GameState:
        if not is_warlock(caster) or caster.class_level < 2:
            raise ValueError("Magical Cunning requires Warlock level 2.")
        if caster.feature_uses.get("magical_cunning", 0) <= 0:
            raise ValueError("Magical Cunning already used (recharges on Long Rest).")
        max_slots, rank = pact_slot_profile(caster.class_level)
        cur = getattr(caster, f"spell_slots_{rank}", 0)
        if cur >= max_slots:
            raise ValueError("Pact Magic spell slots are already full.")
        self._consume_action(caster, magic=True)
        caster.feature_uses["magical_cunning"] -= 1
        regain = magical_cunning_regain_count(caster)
        new_val = min(max_slots, cur + regain)
        setattr(caster, f"spell_slots_{rank}", new_val)
        self._push_log(
            "buff",
            actor=caster.name,
            text=f"{caster.name} uses Magical Cunning, regaining {new_val - cur} Level-{rank} Pact Magic slot(s) ({new_val}/{max_slots}).",
        )
        return self.to_state()

    def _resolve_pact_of_the_blade_toggle(self: GameSession, caster: Unit) -> GameState:
        if not pact_blade_active(caster):
            raise ValueError("Requires Pact of the Blade.")
        if not caster.bonus_available:
            raise ValueError("Bonus Action already spent.")
        self._offer_decision(
            caster,
            "Pact of the Blade",
            f"Choose {caster.name}'s bonded pact weapon damage type:",
            kind="pact_blade_type",
            options=[DecisionOption(id=dt, label=dt.title()) for dt in PACT_BLADE_DAMAGE_TYPES],
            data={},
        )
        return self.to_state()

    def _decide_pact_blade_type(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or option.id not in PACT_BLADE_DAMAGE_TYPES:
            return self.to_state()
        caster.bonus_available = False
        caster.level_choices = {**caster.level_choices, "pact_blade_damage_type": option.id}
        apply_pact_blade_to_unit(caster)
        self._push_log("buff", actor=caster.name, text=f"{caster.name} attunes their Pact Weapon to {option.id.title()} damage.")
        return self.to_state()

    def _resolve_fiendish_resilience_toggle(self: GameSession, caster: Unit) -> GameState:
        if not (is_warlock(caster) and caster.class_level >= 10 and is_subclass(caster, "warlock", "fiend_patron")):
            raise ValueError("Fiendish Resilience requires Fiend Patron Warlock level 10.")
        cur = fiendish_resilience_type(caster)
        self._offer_decision(
            caster,
            "Fiendish Resilience",
            f"Current Resistance: {cur.title()}. Choose a non-Force damage type:",
            kind="fiendish_resilience_type",
            options=[DecisionOption(id=dt, label=dt.title()) for dt in FIENDISH_RESILIENCE_TYPES],
            data={"previous": cur},
        )
        return self.to_state()

    def _decide_fiendish_resilience_type(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip" or option.id not in FIENDISH_RESILIENCE_TYPES:
            return self.to_state()
        prev = data.get("previous", "")
        if prev and prev in caster.damage_resistances:
            caster.damage_resistances = [r for r in caster.damage_resistances if r != prev]
        caster.level_choices = {**caster.level_choices, "fiendish_resilience": option.id}
        if option.id not in caster.damage_resistances:
            caster.damage_resistances = [*caster.damage_resistances, option.id]
        self._push_log("buff", actor=caster.name, text=f"{caster.name}'s Fiendish Resilience grants Resistance to {option.id.title()} damage.")
        return self.to_state()

    # ------------------------------------------------------------------
    # Fiend Patron Dark One's Blessing (L3), Eldritch Smite (L5), Lifedrinker (L9),
    # Gift of the Protectors (L9), and Dark One's Own Luck (L6)
    # ------------------------------------------------------------------

    def _warlock_on_enemy_downed(self: GameSession, victim: Unit, killer: Unit | None) -> None:
        """Fiend Patron L3 Dark One's Blessing (p. 76) & Hex target cleanup."""
        if victim.hp > 0:
            return
        # Clear Hex target lock so Warlock can Transfer Hex on a later turn.
        for u in self.units.values():
            if u.concentrating_ability == "hex" and victim.id in u.concentration_target_ids:
                u.concentration_target_ids = [t for t in u.concentration_target_ids if t != victim.id]
        # Fiend Patron Dark One's Blessing: killer or any Fiend Warlock within 10 ft (2 squares).
        for u in self.units.values():
            if u.hp <= 0 or u.controller == victim.controller or u.controller == "scenery":
                continue
            if not (is_warlock(u) and u.class_level >= 3 and is_subclass(u, "warlock", "fiend_patron")):
                continue
            if (killer is not None and killer.id == u.id) or fp_dist(u, victim) <= 2:
                thp = max(1, ability_modifier(u.charisma) + u.class_level)
                if thp > u.temp_hp:
                    u.temp_hp = thp
                    self._push_log(
                        "buff",
                        actor=u.name,
                        text=f"{u.name}'s Dark One's Blessing grants {thp} Temporary Hit Points.",
                    )

    def _warlock_on_pact_weapon_hit(self: GameSession, attacker: Unit, defender: Unit, *, dice: Dice | None = None, critical: bool = False) -> int:
        """Apply Hex + Lifedrinker (L9) and offer Eldritch Smite (L5) on pact weapon hits."""
        roll_dice = dice or Dice(self.rng)
        extra = self._warlock_apply_hex_bonus_damage(attacker, defender, dice=roll_dice, critical=critical)
        if not pact_blade_active(attacker) or defender.hp <= 0:
            return extra
        # Lifedrinker (L9, p. 73): once per turn +1d6 Necrotic/Psychic/Radiant (+ optional Hit Die heal).
        if (
            attacker.class_level >= 9
            and has_invocation(attacker, "lifedrinker")
            and "lifedrinker" not in attacker.mastery_used
        ):
            attacker.mastery_used = [*attacker.mastery_used, "lifedrinker"]
            dice_cnt = 2 if critical else 1
            raw = roll_dice.roll(dice_cnt, 6)
            dealt = self._hurt(defender, raw, roll_dice, damage_type="necrotic", source=attacker, critical=critical)
            extra += dealt
            heal_note = ""
            if attacker.hp < attacker.hp_max and attacker.hit_dice_spent < attacker.class_level:
                attacker.hit_dice_spent += 1
                healed_raw = max(1, roll_dice.roll(1, 8) + ability_modifier(attacker.constitution))
                before = attacker.hp
                attacker.hp = min(attacker.hp_max, attacker.hp + healed_raw)
                heal_note = f" and drains {attacker.hp - before} HP (1 Hit Die)"
            self._push_log("damage", actor=attacker.name, text=f"{attacker.name}'s Lifedrinker deals +{dealt} necrotic damage{heal_note}.")
        # Eldritch Smite (L5, p. 72): offer Use/Skip decision if Pact slot available.
        if (
            attacker.controller == "player"
            and attacker.class_level >= 5
            and has_invocation(attacker, "eldritch_smite")
            and "eldritch_smite" not in attacker.mastery_used
            and defender.hp > 0
            and self.pending_decision is None
        ):
            _max_slots, pact_rank = pact_slot_profile(attacker.class_level)
            if getattr(attacker, f"spell_slots_{pact_rank}", 0) > 0:
                dice_n = 1 + pact_rank
                self._offer_decision(
                    attacker,
                    "Eldritch Smite",
                    f"{attacker.name} hit {defender.name} with their Pact Weapon. Spend a Level-{pact_rank} Pact slot for +{dice_n}d8 Force damage and knock Prone?",
                    kind="eldritch_smite",
                    options=[DecisionOption(id="use", label=f"Use Eldritch Smite (+{dice_n}d8 Force, L{pact_rank} slot)")],
                    data={"target_id": defender.id, "rank": pact_rank, "critical": critical},
                )
        return extra

    def _decide_eldritch_smite(self: GameSession, attacker: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        target = self.units.get(data["target_id"])
        rank = int(data["rank"])
        if target is None or target.hp <= 0 or getattr(attacker, f"spell_slots_{rank}", 0) <= 0:
            return self.to_state()
        setattr(attacker, f"spell_slots_{rank}", getattr(attacker, f"spell_slots_{rank}") - 1)
        attacker.mastery_used = [*attacker.mastery_used, "eldritch_smite"]
        dice_n = (1 + rank) * (2 if data.get("critical") else 1)
        dice = Dice(self.rng)
        raw = dice.roll(dice_n, 8)
        dealt = self._hurt(target, raw, dice, damage_type="force", source=attacker, critical=bool(data.get("critical")))
        prone_note = ""
        if target.hp > 0 and target.size in {"tiny", "small", "medium", "large", "huge"}:
            if "prone" not in target.conditions:
                target.conditions = [*target.conditions, "prone"]
            prone_note = " and knocks them Prone"
        self._push_log(
            "damage",
            actor=attacker.name,
            text=f"{attacker.name}'s Eldritch Smite (L{rank}) blasts {target.name} for {dealt} Force damage{prone_note}!",
        )
        return self.to_state()

    def _warlock_gift_of_the_protectors(self: GameSession, unit: Unit, *, hp_before: int, instant_death: bool) -> bool:
        """Gift of the Protectors (L9 Pact of the Tome, p. 73): drop to 1 HP instead of 0 (1/LR)."""
        if instant_death or hp_before <= 0 or unit.hp > 0:
            return False
        if not (is_warlock(unit) and unit.class_level >= 9 and has_invocation(unit, "gift_of_the_protectors")):
            return False
        if unit.feature_uses.get("gift_of_the_protectors", 0) <= 0:
            return False
        unit.feature_uses["gift_of_the_protectors"] -= 1
        unit.hp = 1
        unit.conditions = [c for c in unit.conditions if c not in {"unconscious", "downed"}]
        self._push_log("heal", actor=unit.name, text=f"{unit.name}'s Gift of the Protectors prevents death, leaving them at 1 HP!")
        return True

    def _spend_slot_for_ability(self: GameSession, caster: Unit, ability) -> int:
        """Shared slot spender supporting Active Scroll, Warlock at-will/arcanum, Species free cast, and L1–L9 slots."""
        from srd.c5_tier4 import update_tier4_meta
        update_tier4_meta(caster, overchannel_cast_spell=None)
        min_rank = int(ability.slot_level or 0)
        if min_rank <= 0:
            return 0
        if hasattr(self, "_commit_scroll_if_active") and self._commit_scroll_if_active(caster, ability):
            from srd.c5_scrolls import active_scroll_override
            meta = active_scroll_override(caster, ability.id) or {}
            return int(meta.get("level", min_rank) or min_rank)
        req = getattr(ability, "paid_slot_level", None)
        if req is None or req == min_rank:
            if consume_warlock_free_cast(caster, ability.id):
                return min_rank
            if consume_species_free_cast(caster, ability.id):
                return min_rank
        from srd.c5_slots import available_ranks
        ranks = available_ranks(caster, min_rank, ability_id=ability.id)
        if not ranks:
            raise ValueError(f"No level {min_rank}+ spell slots remaining.")
        rank = req if (req is not None and req in ranks) else ranks[0]
        setattr(caster, f"spell_slots_{rank}", getattr(caster, f"spell_slots_{rank}") - 1)
        caster.leveled_spell_this_turn = True
        self._spell_slot_turn.record(caster.id, rank)
        return rank
