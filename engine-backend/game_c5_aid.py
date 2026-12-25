"""Actual Aid cast/application/elapsed-time consumers; shared hooks are explicit.

Aid107, Combining Spell Effects106, Healing/Maximum0 (17), Disciple of Life39,
Targets106, rules/SRD_CC_v5.2.pdf; see NOTICE. Root reviewed Aid's temporary
current/maximum increase as distinct from restoring/regaining HP. The accepted
aggregate-delta source plans own overlap arithmetic; these consumers own actual
Unit mutation, economy, zero-HP cleanup and playback. Shared clocks call elapsed
once, including quiet time; ordinary actor timers must never tick Aid again.
"""

from collections.abc import Iterable

from models import GameState, ImpactSpec, Unit, Vec2
from srd.abilities import enablement, legal_targets
from srd.c5_aid import AidPlan, plan_aid_cast, plan_aid_elapsed, read_aid
from srd.c5_slots import slot_context
from srd.dying import recover_consciousness


def validate_aid_units(units: Iterable[Unit]) -> None:
    """Strict semantic load admission without changing historical bytes."""
    for unit in units:
        read_aid(unit)


class StandaloneAidResolverAdapter:
    """Standalone Aid dispatch adapter outside `GameSession.__mro__`.

    Compose ahead of a non-`GameSession` base (alongside `C5AidMixin`) when
    `_resolve_ability` needs early `aid` routing without reintroducing a
    shadowed override on `C5AidMixin`.
    """

    def _resolve_ability(self, caster: Unit, ability, targets: list[Unit]) -> GameState:
        from game_ability_dispatch import dispatch_aid_early

        dispatched = dispatch_aid_early(self, caster, ability, targets)
        if dispatched is not None:
            return dispatched
        return super()._resolve_ability(caster, ability, targets)


class C5AidMixin:
    def _aid_legal_targets(self, caster: Unit, ability) -> list[Unit]:
        """Use the actual arena's released measured range/clear-path consumer.

        Aid107 has no sight requirement. The registered definition must retain
        requires_seen=False/requires_los=False; common _has_path still refuses
        actual Total Cover. Solid-top targeting is a separate successor until
        its genuine current-support consumer is reviewed and installed.
        """
        return legal_targets(caster, ability, self.units.values(),
                             botanical_context=self.botanical_context)

    def _aid_now_round(self) -> int | None:
        """Use an existing authoritative campaign origin, never guess death time."""
        native_now = getattr(self, "_revival_now", None)
        if native_now is not None:
            now = native_now()
            if now is not None:
                return now
        origin = getattr(self, "campaign_round_origin", None)
        if type(origin) is not int or origin < 0:
            return None
        return origin + max(0, self.round_number - 1)

    def _aid_apply_plan(self, target: Unit, plan: AidPlan, *, now_round: int | None) -> None:
        was_down = target.hp <= 0
        was_dead = target.dead
        target.hp, target.hp_max = plan.hp, plan.hp_max
        target.spell_modifiers["aid_sources"] = plan.ledger.model_dump(mode="json")
        target.feature_uses.pop("aid_bonus", None)
        target.timed_conditions.pop("aid", None)
        target.timed_condition_sources.pop("aid", None)
        target.conditions = [item for item in target.conditions if item != "aid"]
        if plan.new_bonus:
            target.feature_uses["aid_bonus"] = plan.new_bonus
            target.timed_conditions["aid"] = plan.active_remaining_rounds
            target.conditions.append("aid")
        if target.hp <= 0:
            # Actual shared dying consumer removes economy/Concentration and
            # records dropped-weapon/zero_hp sources. This is not damage: no
            # massive-damage/death-failure or Concentration-save RNG event.
            self._remove_dead(target.id)
            if target.hp_max == 0:
                target.temp_hp = 0
                target.dead = True
                if not was_dead:
                    target.death_round = now_round
                    target.death_cause = "hp_max_zero"
        elif was_down and not target.dead:
            # Only zero-HP recovery, not automatic standing/economy refresh;
            # Prone, dropped items, drain and unrelated magical sleep remain.
            recover_consciousness(target)
        if target.dead and not was_dead and target.hp_max > 0:
            target.death_round = now_round
            target.death_cause = "combat"
        if target.dead and not was_dead:
            # Aid expiry can genuinely reach maximum0 after Life Drain. Reuse
            # the actual native observer: one UUID/body owner, no load-time
            # mint and no second death event on another elapsed interval.
            observe = getattr(self, "_observe_native_death", None)
            if observe is not None:
                observe(target, was_dead=was_dead,
                        cause="hp_max_zero" if target.hp_max == 0 else "combat")

    def _aid_elapsed(self, elapsed_rounds: int, *, now_round: int | None = None) -> None:
        """One shared-clock span, all actual recipients, atomic preflight.

        Dead/downed recipients' retained nonconcentration sources still expire.
        All sources tick together; actor count, caster loss, repeat settlement
        and UI polling supply no extra time. The shared clock owns once-only
        admission; this method does not advance or duplicate that clock.
        """
        if type(elapsed_rounds) is not int or elapsed_rounds < 0:
            raise ValueError("Elapsed Aid time must be a nonnegative integer.")
        if now_round is not None and (type(now_round) is not int or now_round < 0):
            raise ValueError("Aid expiry needs an actual nonnegative game round.")
        native_now = getattr(self, "_revival_now", None)
        if elapsed_rounds and native_now is not None:
            actual_now = native_now()
            if actual_now is not None and now_round != actual_now:
                raise ValueError("Aid expiry requires the current authoritative game round.")
        plans = self._aid_elapsed_plans(elapsed_rounds)
        if elapsed_rounds == 0:
            return
        for unit, plan in plans:
            self._aid_apply_plan(unit, plan, now_round=now_round)

    def _aid_elapsed_plans(self, elapsed_rounds: int) -> list[tuple[Unit, AidPlan]]:
        """Validate every carrier; project HP only for actual Aid recipients.

        Empty ledgers have no elapsed HP effect. Do not make the ordinary
        game clock enforce Aid's HP projection rules on unrelated creatures.
        All carrier/mirror reads and active plans finish before any mutation.
        """
        ledgers = [(unit, read_aid(unit)) for unit in self.units.values()]
        return [(unit, plan_aid_elapsed(unit, elapsed_rounds=elapsed_rounds))
                for unit, ledger in ledgers if ledger.sources]

    def _aid_finish_elapsed_round(self, now_round: int) -> None:
        """Settle an actual quiet/final partial round after its native ticks.

        The server clock supplies the endpoint. Preflight every source before
        moving the existing clock origin; no actor turn or polling calls this.
        Native status/death-save events keep their original start-of-round time;
        Aid expiry and its possible maximum-zero death occur at the endpoint.
        """
        if type(now_round) is not int or now_round < 1:
            raise ValueError('Aid needs the actual elapsed-round endpoint.')
        if self._aid_now_round() != now_round - 1:
            raise ValueError('Aid round endpoint must follow the current game clock.')
        self._aid_elapsed_plans(1)
        native_now = getattr(self, '_revival_now', None)
        if native_now is not None and native_now() is not None:
            self._revival_clock_origin += 1
        self.campaign_round_origin = now_round - max(0, self.round_number - 1)
        self._aid_elapsed(1, now_round=now_round)

    def _resolve_aid(self, caster: Unit, ability, targets: list[Unit]) -> GameState:
        if ability.id != "aid" or ability.kind != "spell":
            raise ValueError("This consumer requires the Aid spell.")
        slot = slot_context(ability)
        if slot.paid_rank < 2 or slot.effective_rank < 2:
            raise ValueError("Aid requires a 2nd-level or higher spell slot.")
        if (self.units.get(caster.id) is not caster or not targets
                or len(targets) > 3 or len({target.id for target in targets}) != len(targets)
                or any(self.units.get(target.id) is not target for target in targets)):
            raise ValueError("Choose one to three different allied creatures.")
        enabled, reason, _ = enablement(caster, ability, self.units.values())
        if not enabled:
            raise ValueError(reason or "Aid is not available.")
        legal = {target.id for target in self._aid_legal_targets(caster, ability)}
        if any(target.id not in legal or target.hp_max <= 0 for target in targets):
            raise ValueError("Choose living allies within Aid's range and clear path.")
        plans = [(target, plan_aid_cast(target, caster_id=caster.id,
                  effective_rank=slot.effective_rank, duration_rounds=ability.duration_rounds))
                 for target in targets]
        affected = [(target, plan) for target, plan in plans if plan.beneficial]
        if not affected:
            raise ValueError("No selected creature can gain this Aid benefit.")
        # All closed carriers/targets and the future-benefit envelope were
        # validated before Action, paid slot, Metamagic or RNG can change.
        self._spend_cast(caster, ability)
        for target, plan in affected:
            self._aid_apply_plan(target, plan, now_round=self._aid_now_round())
        self._disarm()
        self.show_deployment_zone = False
        self._push_log("spell", actor=caster.name, attack_name=ability.label,
                       text=f"{caster.name} casts Aid.")
        for target, plan in affected:
            increase = plan.new_bonus - plan.old_bonus
            text = (f"{target.name}'s current and maximum Hit Points increase by {increase}."
                    if increase else f"Aid protects {target.name} for longer.")
            self._push_log("heal", actor=caster.name, target=target.name,
                           attack_name=ability.label, heal=increase, text=text)
            self._queue_ability_playback(caster, target, ability=ability, outcome="hit",
                heal=increase, impact=ImpactSpec(style="heal", asset=ability.icon,
                    origin=Vec2(x=caster.position.x, y=caster.position.y),
                    target=Vec2(x=target.position.x, y=target.position.y)))
        return self.to_state()
