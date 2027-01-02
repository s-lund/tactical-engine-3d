"""Individual combat lifecycle mixin delegating to `game_turn_effects` (R6 C4b).

SRD 5.2 The Order of Combat / Reactions (rules/SRD_CC_v5.2.pdf; attribution: NOTICE).
Stable monster tie order, explicit authored surprise and a player tie chooser are
accepted engine policy.
"""
from __future__ import annotations

from game_turn_effects import (
    EncounterTurnContext,
    advance_initiative,
    build_death_save_callout,
    build_encounter_turn_context,
    build_initiative_views,
    choose_initiative_order,
    is_own_turn,
    next_alert_swap,
    reset_initiative_state,
    roll_initiative,
    run_end_turn_conditions,
    run_round_wrap,
    run_turn_end,
    run_turn_start,
    session_end_condition_hooks,
    session_initiative_callbacks,
    session_round_wrap_hooks,
    session_turn_end_hooks,
    session_turn_start_hooks,
)


class InitiativeMixin:
    def _encounter_turn_context(self) -> EncounterTurnContext:
        return build_encounter_turn_context(self)

    def _reset_initiative(self):
        reset_initiative_state(self)

    def _roll_initiative(self):
        return roll_initiative(self, session_initiative_callbacks(self))

    def _next_alert_swap(self):
        """Feats -> Alert, rules/SRD_CC_v5.2.pdf. Player controls willing allies."""
        return next_alert_swap(self, session_initiative_callbacks(self))

    def _attach_steeds_to_initiative(self):
        """Find Steed p. 130: steed shares owner's Initiative count and acts immediately after."""
        from game_turn_effects import attach_steeds_to_initiative

        attach_steeds_to_initiative(self)

    def _finish_initiative_roll(self):
        from game_turn_effects import finish_initiative_roll

        return finish_initiative_roll(self, session_initiative_callbacks(self))

    def choose_initiative(self, unit_ids):
        return choose_initiative_order(self, unit_ids, session_initiative_callbacks(self))

    def initiative_views(self):
        return build_initiative_views(self)

    def _is_own_turn(self, unit):
        return is_own_turn(self, unit)

    def _start_individual_turn(self, unit, *, encounter_context: EncounterTurnContext | None = None):
        ctx = encounter_context if encounter_context is not None else self._encounter_turn_context()
        return run_turn_start(self, unit, ctx, session_turn_start_hooks(self))

    def _end_individual_turn(self, unit, *, encounter_context: EncounterTurnContext | None = None):
        ctx = encounter_context if encounter_context is not None else self._encounter_turn_context()
        return run_turn_end(self, unit, ctx, session_turn_end_hooks(self))

    def _build_death_save_callout(
        self,
        unit,
        *,
        outcome: str,
        before_hp: int,
        before_stable: bool,
        before_failures: int,
    ):
        return build_death_save_callout(
            self,
            unit,
            outcome=outcome,
            before_hp=before_hp,
            before_stable=before_stable,
            before_failures=before_failures,
        )

    def _finish_individual_turn(self):
        unit = self.units.get(self.active_unit_id)
        if unit is not None:
            self._end_individual_turn(unit)
            # Time Stop (L9, SRD 5.2 p. 169): take 1d4+1 consecutive turns in a row while others freeze.
            ts = (unit.spell_modifiers or {}).get("time_stop")
            if (
                not unit.dead
                and unit.hp > 0
                and isinstance(ts, dict)
                and int(ts.get("turns_left", 0)) > 0
            ):
                rem = int(ts.get("turns_left", 0)) - 1
                if rem <= 0:
                    unit.spell_modifiers.pop("time_stop", None)
                    unit.conditions = [c for c in unit.conditions if c != "time_stop"]
                else:
                    ts["turns_left"] = rem
                self._start_individual_turn(unit)
                self._push_log(
                    "spell", actor=unit.name, attack_name="Time Stop",
                    text=f"Time Stop: {unit.name} takes a consecutive extra turn ({rem} left after this turn).",
                )
                if unit.controller == "player":
                    self.selected_unit_id = unit.id
                    self._recompute_reachable(unit)
                    return self.to_state()
                if unit.hp > 0:
                    self._plan_enemy_turn([unit])
                    if self._pending is not None or self.pending_decision is not None:
                        return self.to_state()
                return self._finish_individual_turn()
        return self._advance_initiative()

    def _end_turn_conditions(self, unit, *, encounter_context: EncounterTurnContext | None = None):
        ctx = encounter_context if encounter_context is not None else self._encounter_turn_context()
        return run_end_turn_conditions(self, unit, ctx, session_end_condition_hooks(self))

    def _advance_initiative(self):
        callbacks = session_initiative_callbacks(self)
        return advance_initiative(
            self,
            callbacks,
            turn_start=lambda unit: self._start_individual_turn(unit),
            turn_end=lambda unit: self._end_individual_turn(unit),
            round_wrap=lambda: run_round_wrap(session_round_wrap_hooks(self)),
        )
