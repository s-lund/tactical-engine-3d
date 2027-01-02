"""C1 Druid (Land's Aid, Wild Companion) & C2 Wave D2 (Find Familiar, Goodberry,
Feather Fall, Unseen Servant) combat resolvers and Reaction hooks.

Canonical rules:
- Druid → Wild Companion (p. 43), Circle of the Land → Land's Aid (p. 46)
- Spell Descriptions → Feather Fall (p. 130), Find Familiar (p. 130),
  Goodberry (p. 137), Unseen Servant (p. 171)
- Rules Glossary → Falling (p. 182), Help (p. 182–183)
Source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from combat import chebyshev_distance, facing_toward
from game_playback import PendingMove
from los import has_los, occluder_cells
from models import DecisionOption, ImpactSpec, Unit, Vec2
from srd.abilities import get_ability, granted_ability_ids_for, unit_spell_save_dc
from srd.dice import Dice
from srd.feature_rules import incapacitated
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.status import remove_status
from srd.wave_d2 import (
    GOODBERRY_DURATION_ROUNDS,
    UNSEEN_SERVANT_DURATION_ROUNDS,
    UNSEEN_SERVANT_MAX_LB,
    active_familiar_of,
    active_unseen_servant_of,
    goodberry_source_for,
    lands_aid_dice,
    lands_aid_sphere_cells,
    make_familiar_owl_unit,
    make_unseen_servant_unit,
    summon_spawn_tiles,
    unseen_servant_command_tiles,
)

if TYPE_CHECKING:
    from game import GameSession


class WaveD2Mixin:
    def _wave_d2_context_block(self: GameSession, ability) -> str | None:
        if not self.allow_arena_summons and ability.id in {
            "wild_companion", "familiar_reappear", "unseen_servant", "find_steed",
        }:
            return "Summoning is unavailable in this encounter."
        return None

    def _adjust_wave_d2_ability_enablement(self: GameSession, caster, ability, units, result):
        enabled, reason, detail = result
        block = self._wave_d2_context_block(ability)
        return (False, block, detail) if block is not None else (enabled, reason, detail)

    # ------------------------------------------------------------------
    # Initiative / summon lifecycle helpers
    # ------------------------------------------------------------------

    def _insert_summon_into_initiative(self: GameSession, summon: Unit) -> None:
        """Find Familiar p. 130: familiar rolls its own Initiative and acts on its own turn."""
        if not self.initiative_order or summon.summon_kind != "familiar":
            return
        if summon.id in self.initiative_order:
            return
        from srd.dice import ability_modifier

        roll = self.rng.randint(1, 20)
        count = roll + ability_modifier(summon.dexterity)
        self.initiative_rolls[summon.id] = [roll]
        self.initiative_counts[summon.id] = count
        active_id = self.active_unit_id
        # Insert in descending initiative order, after monsters on a tie (same policy as _finish_initiative_roll).
        insert_at = len(self.initiative_order)
        for idx, uid in enumerate(self.initiative_order):
            other_count = self.initiative_counts.get(uid, -99)
            if count > other_count:
                insert_at = idx
                break
        self.initiative_order.insert(insert_at, summon.id)
        if active_id and active_id in self.initiative_order:
            self.initiative_index = self.initiative_order.index(active_id)
        self._push_log(
            "check",
            actor=summon.name,
            text=f"{summon.name} rolls Initiative {count} (d20={roll} +1).",
        )

    def _remove_summon_unit(self: GameSession, summon: Unit, *, clear_familiar_state: bool = False) -> None:
        """Remove a summoned unit cleanly from arena units and initiative_order."""
        owner = self.units.get(summon.summon_owner_id)
        if clear_familiar_state and summon.summon_kind == "familiar" and owner is not None:
            if owner.familiar_state:
                owner.familiar_state = {**owner.familiar_state, "active": False, "dismissed": False}
        # Clear any Help distraction sourced by this summon
        for other in self.units.values():
            remove_status(other, spell="familiar_help", source=summon.id)
        active_id = self.active_unit_id
        if summon.id in self.initiative_order:
            removed_idx = self.initiative_order.index(summon.id)
            self.initiative_order.pop(removed_idx)
            self.initiative_counts.pop(summon.id, None)
            self.initiative_rolls.pop(summon.id, None)
            if active_id == summon.id:
                self.initiative_index = min(removed_idx - 1, len(self.initiative_order) - 1)
            elif active_id and active_id in self.initiative_order:
                self.initiative_index = self.initiative_order.index(active_id)
        self.units.pop(summon.id, None)
        if self.selected_unit_id == summon.id:
            self.selected_unit_id = owner.id if owner and owner.id in self.units else None

    def _spawn_party_familiars(self: GameSession) -> None:
        """Place active non-dismissed familiars beside their owners on arena load."""
        from game_district_summons import filter_measured_summon_tiles

        occupied = self._occupied()
        for owner in list(self.units.values()):
            if owner.controller != "player" or owner.hp <= 0 or owner.dead or owner.summon_kind:
                continue
            fstate = owner.familiar_state or {}
            if not fstate.get("active") or fstate.get("dismissed"):
                continue
            if active_familiar_of(owner, self.units.values()) is not None:
                continue
            tiles = filter_measured_summon_tiles(
                self.botanical_context,
                self.units,
                summon_spawn_tiles(owner, 2, self.grid, occupied),
                footprint_w=1,
                footprint_h=1,
                body_feet=5,
            )
            if not tiles:
                tiles = filter_measured_summon_tiles(
                    self.botanical_context,
                    self.units,
                    summon_spawn_tiles(owner, 4, self.grid, occupied),
                    footprint_w=1,
                    footprint_h=1,
                    body_feet=5,
                )
            if not tiles:
                continue
            best = min(
                tiles,
                key=lambda t: (
                    chebyshev_distance((owner.position.x, owner.position.y), (t.x, t.y)),
                    t.y,
                    t.x,
                ),
            )
            fam = make_familiar_owl_unit(
                owner,
                (best.x, best.y),
                creature_type=str(fstate.get("creature_type") or "fey"),
            )
            self.units[fam.id] = fam
            occupied.add((best.x, best.y))

    def _enforce_unseen_servant_range(self: GameSession) -> None:
        """Unseen Servant p. 171: ends if >60 ft from caster or caster dies."""
        for unit in list(self.units.values()):
            if unit.summon_kind != "unseen_servant":
                continue
            owner = self.units.get(unit.summon_owner_id)
            if owner is None or owner.dead:
                self._push_log("spell", actor=unit.name, text=f"{unit.name} dissipates.")
                self._remove_summon_unit(unit)
                continue
            if chebyshev_distance(
                (owner.position.x, owner.position.y),
                (unit.position.x, unit.position.y),
            ) > 12:
                self._push_log(
                    "spell",
                    actor=owner.name,
                    text=f"{unit.name} moves beyond 60 feet of {owner.name} and dissipates.",
                )
                self._remove_summon_unit(unit)

    # ------------------------------------------------------------------
    # Land's Aid (Druid Circle of the Land L3 — SRD 5.2 p. 46)
    # ------------------------------------------------------------------

    def _wave_d2_area_aim_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        origin = (caster.position.x, caster.position.y)
        max_steps = ability.range_feet // 5
        return [
            Vec2(x=x, y=y)
            for x in range(self.grid.width)
            for y in range(self.grid.height)
            if max(abs(x - origin[0]), abs(y - origin[1])) <= max_steps
            and (x, y) not in blockers
            and (origin == (x, y) or has_los(origin, (x, y), blockers))
        ]

    def _wave_d2_area_shape(self: GameSession, caster: Unit, ability, aim: Vec2) -> list[Vec2]:
        blockers = occluder_cells(
            (u for u in self.units.values() if u.controller == "scenery"),
            caster.id,
            "",
        )
        return lands_aid_sphere_cells(
            (aim.x, aim.y),
            width=self.grid.width,
            height=self.grid.height,
            blockers=blockers,
        )

    def _resolve_wave_d2_area(self: GameSession, caster: Unit, ability, aim: Vec2, candidates: list[Unit], action=None):
        """Circle of the Land → Land's Aid p. 46, rules/SRD_CC_v5.2.pdf."""
        from feature_choices import choose
        from srd.spells_l4_l6.magic_jar import soul_only

        enemies = [
            u for u in candidates
            if u.controller != caster.controller and u.controller != "scenery"
            and not u.dead and u.hp > 0 and not u.surrendered
        ]
        injured_allies = [
            u for u in candidates
            if u.controller == caster.controller and not u.dead and u.hp > 0
            and u.hp < u.hp_max and "healing_blocked" not in u.conditions and not soul_only(u)
        ]
        if not enemies and not injured_allies:
            raise ValueError("Choose a point with at least one enemy or injured ally in the 10-foot Sphere.")

        heal_target: Unit | None = None
        if len(injured_allies) == 1:
            heal_target = injured_allies[0]
        elif len(injured_allies) > 1:
            choice, _ = choose(
                caster,
                "lands_aid_heal",
                "Land's Aid — Healing Target",
                "Choose one ally in the 10-foot Sphere to regain Hit Points.",
                [
                    DecisionOption(
                        id=u.id,
                        target_id=u.id,
                        label=f"{u.name} ({u.hp}/{u.hp_max} HP)",
                    )
                    for u in sorted(injured_allies, key=lambda x: (x.hp / max(1, x.hp_max), x.id))
                ],
            )
            heal_target = next((u for u in injured_allies if u.id == choice), None)
            if heal_target is None:
                self._disarm()
                return self.to_state()

        self._spend_cast(caster, ability)
        dice = Dice(self.rng)
        n_dice = lands_aid_dice(caster.class_level)
        dc = unit_spell_save_dc(caster)

        if enemies:
            rolled_dmg = dice.roll(n_dice, 6)
            for target in enemies:
                save = resolve_save(
                    dice,
                    target=target,
                    score=target.constitution,
                    dc=dc,
                    ability="CON",
                    botanical_context=self.botanical_context,
                )
                raw = rolled_dmg // 2 if save.success else rolled_dmg
                dealt = self._hurt(target, raw, dice, damage_type="necrotic", source=caster, spell="lands_aid")
                self._push_log(
                    "save",
                    actor=caster.name,
                    target=target.name,
                    text=(
                        f"{target.name} {'succeeds' if save.success else 'fails'} CON save vs Land's Aid "
                        f"(DC {dc}, total {save.total}) and takes {dealt} Necrotic damage."
                    ),
                )

        if heal_target is not None and not heal_target.dead and heal_target.hp > 0:
            rolled_heal = dice.roll(n_dice, 6)
            before = heal_target.hp
            heal_target.hp = min(heal_target.hp_max, heal_target.hp + rolled_heal)
            gained = heal_target.hp - before
            self._push_log(
                "heal",
                actor=caster.name,
                target=heal_target.name,
                text=f"Land's Aid restores {gained} Hit Points to {heal_target.name} ({n_dice}d6={rolled_heal}).",
            )

        self._disarm()
        primary = enemies[0] if enemies else (heal_target or caster)
        self._queue_ability_playback(
            caster,
            primary,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="column",
                asset="lands_aid",
                origin=Vec2(x=caster.position.x, y=caster.position.y),
                target=aim,
            ),
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Empty-tile abilities: Wild Companion, Familiar Reappear, Unseen Servant
    # ------------------------------------------------------------------

    def _wave_d2_empty_tiles(self: GameSession, caster: Unit, ability) -> list[Vec2]:
        from game_district_summons import filter_measured_summon_tiles

        occupied = (
            set()
            if self.botanical_context is not None
            else self._occupied()
        )
        if ability.id == "wild_companion":
            tiles = summon_spawn_tiles(caster, 2, self.grid, occupied)
            return filter_measured_summon_tiles(
                self.botanical_context, self.units, tiles, footprint_w=1, footprint_h=1, body_feet=5
            )
        if ability.id == "familiar_reappear":
            tiles = summon_spawn_tiles(caster, 6, self.grid, occupied)
            return filter_measured_summon_tiles(
                self.botanical_context, self.units, tiles, footprint_w=1, footprint_h=1, body_feet=5
            )
        if ability.id == "unseen_servant":
            blockers = (
                None
                if self.botanical_context is not None
                else occluder_cells(
                    (u for u in self.units.values() if u.controller == "scenery"),
                    caster.id,
                    "",
                )
            )
            tiles = summon_spawn_tiles(caster, 12, self.grid, occupied, blockers=blockers)
            return filter_measured_summon_tiles(
                self.botanical_context, self.units, tiles, footprint_w=1, footprint_h=1, body_feet=5
            )
        if ability.id == "command_unseen_servant":
            servant = active_unseen_servant_of(caster, self.units.values())
            if servant is None:
                return []
            tiles = unseen_servant_command_tiles(caster, servant, self.grid, occupied)
            return filter_measured_summon_tiles(
                self.botanical_context,
                self.units,
                tiles,
                footprint_w=1,
                footprint_h=1,
                body_feet=5,
                ignore_unit_ids=frozenset({servant.id}),
            )
        return []

    def _resolve_wave_d2_empty_tile(self: GameSession, caster: Unit, ability, dest: Vec2):
        from feature_choices import choose
        from srd.c5_slots import available_ranks
        from srd.metamagic import begin

        legal = self._wave_d2_empty_tiles(caster, ability)
        if not any(t.x == dest.x and t.y == dest.y for t in legal):
            raise ValueError("Choose an eligible unoccupied tile in range.")

        if ability.id == "wild_companion":
            # Classes → Druid → Level 2: Wild Companion p. 43, rules/SRD_CC_v5.2.pdf.
            has_ws = caster.feature_uses.get("wild_shape", 0) > 0
            ranks = available_ranks(caster, 1, ability_id="find_familiar")
            if not has_ws and not ranks:
                raise ValueError("No Wild Shape uses or spell slots remaining.")
            if has_ws and ranks:
                options = [
                    DecisionOption(
                        id="wild_shape",
                        label=f"Expend Wild Shape ({caster.feature_uses['wild_shape']} left)",
                    ),
                    DecisionOption(
                        id=f"slot_{ranks[0]}",
                        label=f"Expend level-{ranks[0]} spell slot ({getattr(caster, f'spell_slots_{ranks[0]}')} left)",
                    ),
                ]
                payment, _ = choose(
                    caster,
                    "wild_companion_cost",
                    "Wild Companion",
                    "Choose whether to spend a Wild Shape use or a spell slot to summon your Fey Owl familiar.",
                    options,
                )
                if payment not in {o.id for o in options}:
                    self._disarm()
                    return self.to_state()
            else:
                payment = "wild_shape" if has_ws else f"slot_{ranks[0]}"

            self._consume_action(caster, magic=True)
            if payment == "wild_shape":
                caster.feature_uses["wild_shape"] -= 1
                cost_label = "Wild Shape"
            else:
                rank = int(payment.split("_", 1)[1])
                from srd.epic_boons import spend_cast_spell_slot
                recalled = spend_cast_spell_slot(
                    caster, rank, self.rng,
                    log_fn=lambda msg: self._push_log("buff", actor=caster.name, text=msg),
                )
                if not recalled:
                    self._spell_slot_turn.record(caster.id, rank)
                caster.leveled_spell_this_turn = True
                cost_label = f"level-{rank} spell slot (recalled)" if recalled else f"level-{rank} spell slot"
            if hasattr(self, "_arm_blink_steps"):
                self._arm_blink_steps(caster, auto_prompt=True)
            self._status_break_invisibility(caster)

            prior = active_familiar_of(caster, self.units.values())
            if prior is not None:
                self._remove_summon_unit(prior, clear_familiar_state=False)
            fam = make_familiar_owl_unit(caster, (dest.x, dest.y), creature_type="fey")
            self.units[fam.id] = fam
            caster.familiar_state = {
                "active": True,
                "dismissed": False,
                "form": "owl",
                "creature_type": "fey",
                "source": "wild_companion",
                "expires_on_long_rest": True,
            }
            self._insert_summon_into_initiative(fam)
            self._push_log(
                "spell",
                actor=caster.name,
                target=fam.name,
                text=(
                    f"{caster.name} expends {cost_label} with Wild Companion, summoning "
                    f"{fam.name} (Fey Owl; lasts until Long Rest)."
                ),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                fam,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="wild_companion",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=dest,
                ),
            )
            return self.to_state()

        if ability.id == "familiar_reappear":
            # Spell Descriptions → Find Familiar p. 130, rules/SRD_CC_v5.2.pdf.
            fstate = caster.familiar_state or {}
            if not (fstate.get("active") and fstate.get("dismissed")):
                raise ValueError("Your familiar is not dismissed.")
            self._consume_action(caster, magic=True)
            ctype = str(fstate.get("creature_type") or "fey")
            fam = make_familiar_owl_unit(caster, (dest.x, dest.y), creature_type=ctype)
            self.units[fam.id] = fam
            caster.familiar_state = {**fstate, "dismissed": False}
            self._insert_summon_into_initiative(fam)
            self._push_log(
                "spell",
                actor=caster.name,
                target=fam.name,
                text=f"{fam.name} reappears from its pocket dimension.",
            )
            self._disarm()
            return self._finish_player_after_action(caster)

        if ability.id == "unseen_servant":
            # Spell Descriptions → Unseen Servant p. 171, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[])
            self._spend_cast(caster, ability)
            prior = active_unseen_servant_of(caster, self.units.values())
            if prior is not None:
                self._remove_summon_unit(prior)
            servant = make_unseen_servant_unit(
                caster,
                (dest.x, dest.y),
                rounds=ability.duration_rounds or UNSEEN_SERVANT_DURATION_ROUNDS,
            )
            self.units[servant.id] = servant
            self._push_log(
                "spell",
                actor=caster.name,
                target=servant.name,
                text=(
                    f"{caster.name} casts Unseen Servant: an Invisible Medium force (AC 10, 1 HP, STR 2) "
                    f"appears at ({dest.x}, {dest.y}) for 1 hour."
                ),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                servant,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="unseen_servant",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=dest,
                ),
            )
            return self.to_state()

        if ability.id == "command_unseen_servant":
            # Spell Descriptions → Unseen Servant p. 171: Bonus Action 15-ft move + object interaction.
            servant = active_unseen_servant_of(caster, self.units.values())
            if servant is None:
                raise ValueError("No active Unseen Servant.")
            if not caster.bonus_available:
                raise ValueError("Bonus Action already spent.")
            caster.bonus_available = False
            start = (servant.position.x, servant.position.y)
            end = (dest.x, dest.y)
            moved = start != end
            if moved:
                servant.facing = facing_toward(start, end)
                servant.position = Vec2(x=dest.x, y=dest.y) and servant.position.model_copy(
                    update={"x": dest.x, "y": dest.y}
                )
            notes = self._unseen_servant_object_interaction(caster, servant, end)
            action_note = f" and {notes}" if notes else " and awaits further command"
            self._push_log(
                "spell",
                actor=caster.name,
                target=servant.name,
                text=f"{caster.name} commands {servant.name} to ({dest.x}, {dest.y}){action_note}.",
            )
            self._disarm()
            if moved:
                self._enqueue(
                    PendingMove(
                        id=self._next_playback_id(),
                        unit_id=servant.id,
                        path=[start, end],
                        facings=[servant.facing],
                        cancellable=False,
                        free=True,
                    )
                )
                return self.to_state()
            return self._finish_player_after_action(caster)

        raise ValueError(f"Unsupported Wave D2 empty-tile ability: {ability.id}")

    def _unseen_servant_object_interaction(
        self: GameSession, caster: Unit, servant: Unit, pos: tuple[int, int]
    ) -> str:
        """Unseen Servant p. 171: retrieve dropped weapon (<=30 lb) or kindle adjacent torch."""
        from srd.equipment import WEAPONS

        # 1) Retrieve a dropped weapon within 5 ft (<= 30 lb)
        for hero in sorted(self.units.values(), key=lambda u: u.id):
            if hero.controller != caster.controller or not hero.dropped_weapon:
                continue
            drop_pos = (
                (hero.dropped_weapon_at.x, hero.dropped_weapon_at.y)
                if hero.dropped_weapon_at is not None
                else (hero.position.x, hero.position.y)
            )
            if chebyshev_distance(pos, drop_pos) > 1:
                continue
            wid = (hero.equipped_weapon_id or "").split(":", 1)[0]
            wdef = WEAPONS.get(wid)
            if wdef is not None and wdef.weight_lb > UNSEEN_SERVANT_MAX_LB:
                continue
            hero.dropped_weapon = False
            hero.dropped_weapon_at = None
            return f"retrieves {hero.name}'s dropped {hero.attack_name or 'weapon'}"

        # 2) Light an unlit carried torch on an adjacent ally (Unseen Servant: lighting fires)
        for hero in sorted(self.units.values(), key=lambda u: u.id):
            if hero.controller != caster.controller or hero.hp <= 0 or hero.summon_kind:
                continue
            if chebyshev_distance(pos, (hero.position.x, hero.position.y)) > 1:
                continue
            lstate = getattr(hero, "light_state", None)
            if isinstance(lstate, dict) and lstate.get("held") == "torch" and not lstate.get("lit"):
                lstate["lit"] = True
                if not lstate.get("fuel_rounds"):
                    lstate["fuel_rounds"] = 600
                self._refresh_area_projection()
                return f"lights {hero.name}'s torch"

        return ""

    # ------------------------------------------------------------------
    # Direct / self / unit spells: Goodberry, Eat Goodberry, Familiar Help/Dismiss
    # ------------------------------------------------------------------

    def _resolve_wave_d2_spell(self: GameSession, caster: Unit, ability, targets: list[Unit], action=None):
        from srd.metamagic import begin

        spell = ability.id

        if spell == "goodberry":
            # Spell Descriptions → Goodberry p. 137, rules/SRD_CC_v5.2.pdf.
            begin(self, caster, ability, targets=[caster])
            self._spend_cast(caster, ability)
            caster.feature_uses["goodberries"] = caster.feature_uses.get("goodberries", 0) + 10
            caster.timed_conditions["goodberry_stock"] = GOODBERRY_DURATION_ROUNDS
            total = caster.feature_uses["goodberries"]
            self._push_log(
                "spell",
                actor=caster.name,
                text=(
                    f"{caster.name} casts Goodberry, conjuring 10 magical berries "
                    f"({total} in hand; lasts 24 hours; Bonus Action to eat for 1 HP)."
                ),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="heal",
                    asset="goodberry",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "eat_goodberry":
            # Spell Descriptions → Goodberry p. 137: Bonus Action eat 1 berry (+1 HP).
            source = goodberry_source_for(caster, self.units.values())
            if source is None:
                raise ValueError("No Goodberries available within reach.")
            if caster.hp <= 0 or caster.dead:
                raise ValueError("Unconscious creatures cannot eat a Goodberry.")
            if "healing_blocked" in caster.conditions:
                raise ValueError("Chill Touch prevents regaining Hit Points.")
            if caster.hp >= caster.hp_max:
                raise ValueError("Already at full Hit Points.")
            if not caster.bonus_available:
                raise ValueError("Bonus Action already spent.")
            caster.bonus_available = False
            left = max(0, source.feature_uses.get("goodberries", 0) - 1)
            if left > 0:
                source.feature_uses["goodberries"] = left
            else:
                source.feature_uses.pop("goodberries", None)
                source.timed_conditions.pop("goodberry_stock", None)
            before = caster.hp
            caster.hp = min(caster.hp_max, caster.hp + 1)
            gained = caster.hp - before
            from_note = "" if source.id == caster.id else f" from {source.name}"
            self._push_log(
                "heal",
                actor=caster.name,
                target=caster.name,
                text=f"{caster.name} eats a Goodberry{from_note} and regains {gained} Hit Point ({left} left).",
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                caster,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="heal",
                    asset="goodberry",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=caster.position.x, y=caster.position.y),
                ),
            )
            return self.to_state()

        if spell == "familiar_help":
            # Rules Glossary → Help [Action] p. 183 & Find Familiar p. 130, rules/SRD_CC_v5.2.pdf.
            target = targets[0]
            self._consume_action(caster, magic=False)
            self._add_status(
                caster,
                target,
                "familiar_help",
                ["familiar_help"],
                rounds=1,
                concentration=False,
            )
            self._push_log(
                "buff",
                actor=caster.name,
                target=target.name,
                text=(
                    f"{caster.name} uses Help to distract {target.name}: the next ally attack roll "
                    f"against {target.name} before {caster.name}'s next turn has Advantage."
                ),
            )
            self._disarm()
            self._queue_ability_playback(
                caster,
                target,
                ability=ability,
                outcome="hit",
                impact=ImpactSpec(
                    style="buff",
                    asset="help",
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y),
                ),
            )
            return self.to_state()

        if spell == "familiar_dismiss":
            fam = active_familiar_of(caster, self.units.values())
            if fam is None:
                raise ValueError("No active familiar on the battlefield.")
            self._consume_action(caster, magic=True)
            self._remove_summon_unit(fam, clear_familiar_state=False)
            caster.familiar_state = {**caster.familiar_state, "active": True, "dismissed": True}
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} temporarily dismisses {fam.name} into its pocket dimension.",
            )
            self._disarm()
            return self._finish_player_after_action(caster)

        if spell == "unseen_servant_dismiss":
            srv = active_unseen_servant_of(caster, self.units.values())
            if srv is None:
                raise ValueError("No active Unseen Servant.")
            self._remove_summon_unit(srv)
            self._push_log(
                "spell",
                actor=caster.name,
                text=f"{caster.name} dismisses {srv.name}.",
            )
            self._disarm()
            return self._finish_player_after_action(caster)

        raise ValueError(f"Unsupported Wave D2 spell: {spell}")

    # ------------------------------------------------------------------
    # Feather Fall Reaction (SRD 5.2 p. 130)
    # ------------------------------------------------------------------

    def _feather_fall_requires_subtle(self: GameSession, unit: Unit) -> bool:
        from srd.components import component_block_reason

        return (
            component_block_reason(
                unit, get_ability("feather_fall"), self.units.values(), subtle=False
            )
            is not None
        )

    def _feather_fall_slots(self: GameSession, unit: Unit) -> list[int | str]:
        from srd.components import component_block_reason
        from srd.magic_initiate import free_cast_available

        # Quiet exploration elapsed rounds settle synchronously with no
        # interactive combat Reaction queue; measured combat uses the
        # PendingMeasuredFall continuation.
        quiet_mode = (
            callable(getattr(self, "_is_quiet_botanical_mode", None))
            and self._is_quiet_botanical_mode()
        )
        if (
            quiet_mode
            or unit.controller != "player"
            or unit.hp <= 0
            or unit.dead
            or incapacitated(unit)
            or not unit.reaction_available
            or {"rage", "wild_shape"} & set(unit.conditions)
            or "feather_fall" not in granted_ability_ids_for(unit)
            or (self._is_own_turn(unit) and "quickened_used" in unit.conditions)
        ):
            return []
        ff = get_ability("feather_fall")
        if component_block_reason(unit, ff, self.units.values(), subtle=False) is not None:
            from srd.metamagic import COSTS, known

            if not (
                known(unit, "subtle")
                and unit.feature_uses.get("sorcery_points", 0) >= COSTS["subtle"]
            ):
                return []
            if component_block_reason(unit, ff, self.units.values(), subtle=True) is not None:
                return []
        options: list[int | str] = []
        if free_cast_available(unit, "feather_fall"):
            options.append("free")
        if unit.id not in self._spell_slot_turn.paid_casts:
            for level in (1, 2, 3):
                if getattr(unit, f"spell_slots_{level}") > 0:
                    if level == 1 and "free" in options:
                        continue
                    options.append(level)
        return options

    def _feather_fall_eligible_reactors(
        self: GameSession,
        falling_ids: list[str],
        *,
        skip_reactor_ids: set[str] | None = None,
    ) -> list[tuple[Unit, list[str], list[int | str]]]:
        """Find player casters able to react with Feather Fall for falling creatures within 60 ft."""
        from contextlib import nullcontext

        skipped = skip_reactor_ids or set()
        roster = list(self.units.values())
        measured = self.botanical_context is not None
        blockers = (
            set()
            if measured
            else occluder_cells((u for u in roster if u.controller == "scenery"), "", "")
        )
        if measured and getattr(self, "_botanical_scene_owner", None) is not None:
            from game_botanical_support_actions import support_action_scope
            from game_botanical_object_support import actual_support_distance_feet

            scope = support_action_scope(self)
            dist_fn = lambda a, b: actual_support_distance_feet(self, a, b)
        elif measured:
            from adventure.botanical_flight_reach import footprint_distance_feet

            scope = nullcontext()
            dist_fn = lambda a, b: footprint_distance_feet(self.botanical_context.geometry, a, b)
        else:
            scope = nullcontext()
            dist_fn = None

        found: list[tuple[Unit, list[str], list[int | str]]] = []
        with scope:
            for reactor in sorted(roster, key=lambda u: u.id):
                if reactor.id in skipped:
                    continue
                slots = self._feather_fall_slots(reactor)
                if not slots:
                    continue
                covered: list[str] = []
                for fid in falling_ids:
                    falling = self.units.get(fid)
                    if falling is None or falling.dead:
                        continue
                    if measured:
                        if dist_fn(reactor, falling) > 60:
                            continue
                    else:
                        if chebyshev_distance(
                            (reactor.position.x, reactor.position.y),
                            (falling.position.x, falling.position.y),
                        ) > 12:
                            continue
                    if falling.id != reactor.id:
                        if not observer_can_see(
                            reactor, falling, roster, botanical_context=self.botanical_context
                        ):
                            continue
                        if not measured and not has_los(
                            (reactor.position.x, reactor.position.y),
                            (falling.position.x, falling.position.y),
                            blockers,
                        ):
                            continue
                    covered.append(falling.id)
                    if len(covered) >= 5:
                        break
                if covered:
                    found.append((reactor, covered, slots))
        return found

    def _offer_measured_feather_fall(
        self: GameSession,
        entries: list[tuple[Unit, object]],
        *,
        support_loss: bool = False,
        skip_reactor_ids: set[str] | None = None,
    ):
        """Offer Feather Fall for measured botanical falls while keeping pre-landing state intact."""
        from game_c5_flight import PendingMeasuredFall

        live_entries = [
            (actor, plan)
            for actor, plan in entries
            if actor is not None
            and self.units.get(actor.id) is actor
            and not actor.dead
            and plan.drop_feet >= 10
        ]
        if not live_entries:
            return ()
        reactors = self._feather_fall_eligible_reactors(
            [actor.id for actor, _ in live_entries],
            skip_reactor_ids=skip_reactor_ids,
        )
        if reactors:
            reactor, covered, slots = reactors[0]
            needs_subtle = self._feather_fall_requires_subtle(reactor)
            suffix = " (Subtle Spell, 1 SP)" if needs_subtle else ""
            names = ", ".join(self.units[fid].name for fid in covered if fid in self.units)
            max_drop = max(plan.drop_feet for actor, plan in live_entries if actor.id in covered)
            measured_falls = {
                actor.id: PendingMeasuredFall(
                    actor_id=actor.id,
                    plan=plan,
                    support_loss=support_loss or plan.start.mode == "ground",
                )
                for actor, plan in live_entries
            }
            self._offer_decision(
                reactor,
                "Feather Fall",
                (
                    f"{names} {'is' if len(covered) == 1 else 'are'} falling {max_drop} feet! "
                    f"Spend your Reaction and a spell slot to slow the descent and prevent all falling damage."
                ),
                kind="feather_fall",
                options=[
                    DecisionOption(id="use_free", label="Use Magic Initiate free cast" + suffix)
                    if level == "free"
                    else DecisionOption(id=f"use_{level}", label=f"Use level-{level} slot" + suffix)
                    for level in slots
                ],
                data={
                    "entries": [(actor.id, plan.drop_feet) for actor, plan in live_entries],
                    "measured_falls": measured_falls,
                    "covered": covered,
                    "subtle": needs_subtle,
                    "skipped_reactors": list(skip_reactor_ids or ()),
                },
            )
            return None
        settled = []
        for actor, plan in live_entries:
            fresh = self._refresh_measured_fall_plan(actor, plan, support_loss=support_loss or plan.start.mode == "ground")
            result = self._run_fall_plan(actor, fresh, skip_feather_fall=True)
            if result is not None:
                settled.append(result)
        return tuple(settled)

    def _refresh_measured_fall_plan(self: GameSession, actor: Unit, original_plan, *, support_loss: bool):
        """Re-derive the measured fall plan from live pre-landing state before settling."""
        if support_loss:
            from game_botanical_object_support import support_loss_plan
            fresh = support_loss_plan(self, actor)
        else:
            from adventure.botanical_runtime_bodies import runtime_fall_plan
            fresh = runtime_fall_plan(self, actor)
        if fresh.start != original_plan.start:
            raise ValueError("feather_fall_measured_prelanding_position_changed")
        return fresh

    def _trigger_fall(
        self: GameSession,
        entries: list[tuple[str, int]],
        *,
        skip_reactor_ids: set[str] | None = None,
    ):
        """Resolve one or more falls (actor_id, drop_feet), pausing for Feather Fall Reaction first."""
        eligible_falls = [
            (aid, drop)
            for aid, drop in entries
            if drop >= 10 and aid in self.units and not self.units[aid].dead
        ]
        if not eligible_falls:
            return ()
        reactors = self._feather_fall_eligible_reactors(
            [aid for aid, _ in eligible_falls],
            skip_reactor_ids=skip_reactor_ids,
        )
        if reactors:
            reactor, covered, slots = reactors[0]
            needs_subtle = self._feather_fall_requires_subtle(reactor)
            suffix = " (Subtle Spell, 1 SP)" if needs_subtle else ""
            names = ", ".join(self.units[fid].name for fid in covered if fid in self.units)
            max_drop = max(drop for aid, drop in eligible_falls if aid in covered)
            self._offer_decision(
                reactor,
                "Feather Fall",
                (
                    f"{names} {'is' if len(covered) == 1 else 'are'} falling {max_drop} feet! "
                    f"Spend your Reaction and a spell slot to slow the descent and prevent all falling damage."
                ),
                kind="feather_fall",
                options=[
                    DecisionOption(id="use_free", label="Use Magic Initiate free cast" + suffix)
                    if level == "free"
                    else DecisionOption(id=f"use_{level}", label=f"Use level-{level} slot" + suffix)
                    for level in slots
                ],
                data={
                    "entries": eligible_falls,
                    "covered": covered,
                    "subtle": needs_subtle,
                    "skipped_reactors": list(skip_reactor_ids or ()),
                },
            )
            return None
        return self._apply_unmitigated_falls(eligible_falls)

    def _apply_unmitigated_falls(self: GameSession, entries: list[tuple[str, int]]):
        """Rules Glossary → Falling p. 182: 1d6 Bludgeoning per 10 ft (max 20d6) + Prone on damage."""
        dice = Dice(self.rng)
        results = []
        for aid, drop_feet in entries:
            actor = self.units.get(aid)
            if actor is None or actor.dead:
                continue
            actor.movement_mode = "ground"
            actor.flight_altitude_feet = 0
            actor.hover_z = 0
            n_dice = min(20, max(0, drop_feet // 10))
            rolled = dice.roll(n_dice, 6) if n_dice > 0 else 0
            taken = self._hurt(actor, rolled, dice, damage_type="bludgeoning") if rolled else 0
            if taken > 0 and "prone" not in actor.conditions and not actor.dead:
                actor.conditions.append("prone")
            self._push_log(
                "check",
                actor=actor.name,
                text=(
                    f"{actor.name} falls {drop_feet} feet and takes {taken} Bludgeoning damage"
                    + (" (falls Prone)." if taken > 0 and not actor.dead else ".")
                ),
            )
            results.append((aid, drop_feet, taken))
        return tuple(results)

    def _decide_feather_fall(self: GameSession, reactor: Unit, option, data: dict, action):
        """Spell Descriptions → Feather Fall p. 130, rules/SRD_CC_v5.2.pdf."""
        if action.allocations:
            raise ValueError("Feather Fall does not allocate resources.")
        entries: list[tuple[str, int]] = list(data["entries"])
        measured_falls: dict = dict(data.get("measured_falls") or {})
        covered: list[str] = list(data["covered"])
        skipped = set(data.get("skipped_reactors", ()))
        self.pending_decision = None
        self._decision_data = {}

        if option.id == "skip":
            skipped.add(reactor.id)
            if measured_falls:
                remaining = [
                    (self.units[aid], measured_falls[aid].plan)
                    for aid, _ in entries
                    if aid in measured_falls and aid in self.units and not self.units[aid].dead
                ]
                any_support_loss = any(measured_falls[aid].support_loss for aid, _ in entries if aid in measured_falls)
                out = self._offer_measured_feather_fall(
                    remaining,
                    support_loss=any_support_loss,
                    skip_reactor_ids=skipped,
                )
                if out is None:
                    return self.to_state()
                return self._finish_measured_feather_fall()
            out = self._trigger_fall(entries, skip_reactor_ids=skipped)
            if out is None:
                return self.to_state()
            return self._advance_queue()

        available = self._feather_fall_slots(reactor)
        use_subtle = bool(data.get("subtle")) or self._feather_fall_requires_subtle(reactor)
        if use_subtle:
            from srd.metamagic import COSTS, known

            if not (
                known(reactor, "subtle")
                and reactor.feature_uses.get("sorcery_points", 0) >= COSTS["subtle"]
            ):
                raise ValueError("Subtle Spell requires 1 Sorcery Point to cast Feather Fall here.")
        if option.id == "use_free":
            if "free" not in available:
                raise ValueError("That Feather Fall free cast or Reaction is no longer available.")
            from srd.magic_initiate import free_use_key_for_spell

            mi_key = free_use_key_for_spell(reactor, "feather_fall")
            assert mi_key is not None
            reactor.feature_uses[mi_key] -= 1
        else:
            level = int(option.id.rsplit("_", 1)[1])
            if level not in available:
                raise ValueError("That Feather Fall slot or Reaction is no longer available.")
            from srd.epic_boons import spend_cast_spell_slot
            recalled = spend_cast_spell_slot(
                reactor, level, self.rng,
                log_fn=lambda msg: self._push_log("buff", actor=reactor.name, text=msg),
            )
            if not recalled:
                self._spell_slot_turn.record(reactor.id, level)
        if use_subtle:
            from srd.metamagic import COSTS

            reactor.feature_uses["sorcery_points"] -= COSTS["subtle"]
            if reactor.metamagic_readied == "subtle":
                reactor.metamagic_readied = ""
        reactor.reaction_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(reactor, "Reaction")
        if self._is_own_turn(reactor):
            reactor.leveled_spell_this_turn = True
        self._status_break_invisibility(reactor)
        if not use_subtle:
            self._end_hide_if_any(reactor, "Verbal spell")

        saved_names: list[str] = [
            self.units[fid].name for fid in covered if fid in self.units
        ]
        subtle_note = " with Subtle Spell" if use_subtle else ""
        verb = (
            "descends safely and takes"
            if len(saved_names) == 1
            else "descend safely and take"
        )
        self._push_log(
            "spell",
            actor=reactor.name,
            text=(
                f"{reactor.name} casts Feather Fall{subtle_note}: "
                f"{', '.join(saved_names)} {verb} no falling damage!"
            ),
        )
        if measured_falls:
            for fid in covered:
                falling = self.units.get(fid)
                pending_fall = measured_falls.get(fid)
                if falling is None or pending_fall is None:
                    continue
                fresh = self._refresh_measured_fall_plan(
                    falling,
                    pending_fall.plan,
                    support_loss=pending_fall.support_loss,
                )
                self._run_fall_plan(falling, fresh, feather_fall_protected=True)
            uncovered = [
                (self.units[aid], measured_falls[aid].plan)
                for aid, _ in entries
                if aid not in set(covered)
                and aid in measured_falls
                and aid in self.units
                and not self.units[aid].dead
            ]
            if uncovered:
                any_support_loss = any(
                    measured_falls[aid].support_loss
                    for aid, _ in entries
                    if aid not in set(covered) and aid in measured_falls
                )
                out = self._offer_measured_feather_fall(
                    uncovered,
                    support_loss=any_support_loss,
                    skip_reactor_ids=skipped,
                )
                if out is None:
                    return self.to_state()
            return self._finish_measured_feather_fall()

        for fid in covered:
            falling = self.units.get(fid)
            if falling is None:
                continue
            falling.movement_mode = "ground"
            falling.flight_altitude_feet = 0
            falling.hover_z = 0
        uncovered = [(aid, drop) for aid, drop in entries if aid not in set(covered)]
        if uncovered:
            out = self._trigger_fall(uncovered, skip_reactor_ids=skipped)
            if out is None:
                return self.to_state()
        return self._advance_queue()

    def _finish_measured_feather_fall(self: GameSession):
        """Resume combat queue with active support-action geometry if landing registered a top."""
        if getattr(self, "_botanical_scene_owner", None) is not None:
            from game_botanical_support_actions import support_action_scope

            with support_action_scope(self):
                self._check_combat_over()
                return self._advance_queue()
        self._check_combat_over()
        return self._advance_queue()
