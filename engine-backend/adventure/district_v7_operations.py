"""Candidate7 encounter checks through the real district transaction primitives.

This mixin requires separately installed version7 composition dispatch. It does
not register an adventure, alter historical validators or provide admission by
capability flag. Ability Checks, SRD_CC_v5.2.pdf; existing resolvers, see NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from adventure import candidate as c
from adventure import candidate_v7 as c7
from adventure import district_services as services
if TYPE_CHECKING:
    from adventure.district import Work


class DistrictV7OperationsMixin:
    """Install before DistrictSession (or CampaignSession) in the class MRO.

    The ordinary session retains transaction copies, optional-check replay,
    revision checks, RNG, durable publication, deployment and recovery ownership.
    All unrelated actions delegate to that session unchanged.
    """

    def _v7_encounter(self, encounter_id: str):
        from adventure.district import IntentError

        encounter = self.encounters.get(encounter_id)
        if not isinstance(encounter, c7.Encounter):
            return None
        owner = self.program.owner.get(encounter_id)
        package = next((p for p in self.packages if p.id == owner), None)
        if (package is None or not isinstance(package.ir, c7.Candidate)
                or not any(row == encounter for row in package.ir.encounters)):
            raise IntentError('v7_actual_encounter_owner_required')
        flag = encounter.alerted_flag
        if flag is not None:
            definition = self.flags.get(flag)
            if (definition is None or definition.initial
                    or self.program.owner.get(flag) != owner
                    or sum(getattr(row, 'alerted_flag', None) == flag
                           for row in self.program.encounters) != 1):
                raise IntentError('v7_owned_initially_false_alert_latch_required')
        return encounter

    def _v7_check_context(self, action, state, hero=None, *, after_time=False):
        from adventure.district import IntentError

        resolution = action.resolution
        if not isinstance(resolution, c7.EncounterCheck):
            raise IntentError('v7_typed_encounter_check_required')
        encounter = self._v7_encounter(resolution.failure_encounter)
        if (encounter is None or self.program.owner.get(action.id)
                != self.program.owner.get(encounter.id)
                or action.location != encounter.location or action.trigger != 'player'
                or action.confirmation is None or action.duration_rounds < 1
                or action.navigation is not None or action.mirror_of is not None):
            raise IntentError('v7_confirmed_local_timed_encounter_check_required')
        success = resolution.success.effects
        if (len(success) != 1 or not isinstance(success[0], c.ResolveEncounter)
                or success[0].encounter != encounter.id or success[0].method != 'peaceful'
                or resolution.failure.effects):
            raise IntentError('v7_encounter_check_outcome_contract_required')
        self._exploring(state)
        if state.location != encounter.location:
            raise IntentError('encounter_wrong_location')
        if state.encounters[encounter.id] != 'unresolved':
            raise IntentError('encounter_already_resolved')
        if encounter.reward_event in state.claimed_rewards:
            raise IntentError('encounter_reward_already_claimed')
        if encounter.alerted_flag is not None and state.flags[encounter.alerted_flag]:
            raise IntentError('encounter_already_alerted')
        if not after_time and self.locations[state.location].lighting == 'dark':
            if not services.has_light(state, action.duration_rounds):
                raise IntentError('insufficient_carried_light')
        # View filtering calls this without a selected hero; execution supplies it.
        if hero is not None and not services.eligible(state, hero):
            raise IntentError('eligible_selected_hero_required')
        return encounter

    def _guard(self, action, state, *, callback=False):
        super()._guard(action, state, callback=callback)
        if isinstance(action.resolution, c7.EncounterCheck):
            self._v7_check_context(action, state)

    def _preflight(self, result, state, *, combat=False):
        from adventure.district import IntentError

        latches = {row.alerted_flag for row in self.program.encounters
                   if isinstance(row, c7.Encounter) and row.alerted_flag is not None}
        if any(isinstance(effect, c.SetFlag) and effect.flag in latches
               for effect in result.effects):
            raise IntentError('engine_owned_alert_latch_write_forbidden')
        return super()._preflight(result, state, combat=combat)

    def _start_encounter(self, work: Work, encounter_id: str):
        from adventure.district import IntentError

        encounter = self._v7_encounter(encounter_id)
        if encounter is None:
            return super()._start_encounter(work, encounter_id)
        state = work.state
        self._exploring(state)
        if (state.encounters[encounter_id] != 'unresolved'
                or encounter.reward_event in state.claimed_rewards):
            raise IntentError('encounter_already_resolved')
        if state.location not in self._encounter_locations(encounter_id):
            raise IntentError('encounter_wrong_location')
        # Latch only after actual arena construction succeeds. The surrounding
        # transaction publishes arena, state and RNG together or discards all.
        super()._start_encounter(work, encounter_id)
        if encounter.alerted_flag is not None:
            state.flags[encounter.alerted_flag] = True

    def execute(self, action_id: str, *, expected_revision: int, hero: str | None = None,
                confirmed: bool = False, operation_intent=None):
        from adventure.district import IntentError, condition

        action = self.actions.get(action_id)
        if action is None or not isinstance(action.resolution, c7.EncounterCheck):
            return super().execute(action_id, expected_revision=expected_revision,
                hero=hero, confirmed=confirmed, operation_intent=operation_intent)

        def mutate(work: Work):
            # Re-enter the same guards on every normal Use/Skip replay. No
            # authored success assertions or speculative costs reach live state.
            state = work.state
            self._guard(action, state)
            if confirmed is not True:
                raise IntentError('confirmation_required')
            if operation_intent is not None:
                raise IntentError('encounter_check_has_no_operation_arguments')
            if hero is None:
                raise IntentError('eligible_selected_hero_required')
            encounter = self._v7_check_context(action, state, hero)
            checkpoint = (state.model_copy(deep=True), work.rng.getstate())
            resolution = action.resolution
            roll = services.roll_check(state, work.rng, hero, resolution.skill, resolution.dc)
            result = resolution.success if roll.success else resolution.failure
            self._preflight(result, state)
            services.elapse(state, action.duration_rounds, work.rng, program=self.program, work=work)
            # Full-duration fuel was proven before the elapsed interval. Exact
            # fuel may expire at its end; do not demand another whole interval.
            self._v7_check_context(action, state, hero, after_time=True)
            state.attempts[resolution.attempt] = roll
            if roll.success:
                # Sole peaceful resolution preserves actual dead/unconscious/
                # departed outcomes; the legacy reset-to-alive is not called.
                self._resolve_encounter(work, encounter.id, 'peaceful', preserve_outcomes=True)
            else:
                work.checkpoint = checkpoint
                self._start_encounter(work, encounter.id)
            self._complete_action(action, state)
            state.messages.extend(m.text for m in result.messages if self._condition(m.when, state, work=work))
            if state.mode == 'explore':
                state.dialogue_actor = action.speaker

        return self._transaction(expected_revision, mutate, optional=True)
