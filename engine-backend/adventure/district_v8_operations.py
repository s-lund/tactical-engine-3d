"""Candidate8 consumers for separately reviewed native shared-session hooks.

No admission flags, monkey-patched sessions or fallback operation handlers. The
existing Program, State6, real transaction/replay, light and eligibility services
retain authority. Object/Web round handlers are a separate integration. NOTICE.
"""
from __future__ import annotations

from adventure import candidate as c
from adventure import candidate_v8 as c8
from adventure import district_services as services


def visual_witness(state, program) -> bool:
    """Existing quiet visual-inspector eligibility at the actual current room."""
    location = next((row for row in program.locations if row.id == state.location), None)
    return bool(location is not None
        and (location.lighting != 'dark' or services.has_light(state, 0))
        and any(services.eligible(state, hero, visual=True) for hero in state.party.units))


def actor_visible(actor_id, state, program) -> bool:
    actor = next((row for row in program.actors if row.id == actor_id), None)
    return bool(actor is not None and actor.id in program.owner
        and actor.location == state.location and state.actor_outcomes.get(actor_id) == 'alive'
        and visual_witness(state, program))


def condition_v8(value, state, program=None, operation_target=None):
    """One atomic predicate; None delegates to the inherited condition language.

    operation_target is server-owned (encounter, target ID) from an actual
    completed free-Web handler. Ordinary scene/route calls have no such context.
    """
    if isinstance(value, c8.ActionCompleted):
        return (value.action in state.used_actions) == value.value
    if isinstance(value, c8.ActorOutcome):
        return state.actor_outcomes.get(value.actor) in value.states
    if isinstance(value, c8.ActorVisible):
        if program is None:
            raise TypeError('actual_program_required_for_actor_visibility')
        return actor_visible(value.actor, state, program) == value.value
    if isinstance(value, c8.VisualWitness):
        if program is None:
            raise TypeError('actual_program_required_for_visual_witness')
        return visual_witness(state, program) == value.value
    if isinstance(value, c8.RetainedWeb):
        return any(web.encounter == value.encounter and web.location == state.location and web.hp > 0
                   for web in state.monster_webs.values()) == value.value
    if isinstance(value, c8.TargetWebDestroyed):
        if operation_target is None or operation_target[0] != value.encounter:
            return False
        web = state.monster_webs.get(operation_target[1])
        return bool(web is not None and web.encounter == value.encounter
                    and web.location == state.location and web.hp == 0
                    and web.destroyed_round is not None)
    return None


def cache_container_open(definition, state) -> bool:
    key = getattr(definition, 'container', None)
    return key is None or key in state.containers and state.containers[key].status == 'open'


def cache_collection_lighted(definition, state, program) -> bool:
    key = getattr(definition, 'container', None)
    if key is None:
        return True
    container = next((row for row in program.containers if row.id == key), None)
    return bool(container is not None and (not container.requires_light or services.has_light(state, 0)))


class DistrictV8OperationsMixin:
    """Native MRO consumer; integration must install the reviewed shared hooks."""

    def _is_v8_owned(self, entity_id):
        owner = self.program.owner.get(entity_id)
        return any(package.id == owner and isinstance(package.ir, c8.Candidate) for package in self.packages)

    def _complete_action(self, action, state):
        # used_actions is durable declared-action storage. once controls guarding,
        # independently: repeatable completed actions remain available.
        if action.once or self._is_v8_owned(action.id):
            state.used_actions.add(action.id)

    def _elapse_action(self, work, action):
        def mandatory(value, atom):
            if isinstance(value, c.All):
                return any(mandatory(child, atom) for child in value.conditions)
            if isinstance(value, c.AnyOf):
                return all(mandatory(child, atom) for child in value.conditions)
            return atom(value)
        rounds = action.duration_rounds
        full_light = mandatory(action.requires, lambda value:
            isinstance(value, c.Light) and value.active and value.minimum_rounds >= rounds)
        if self._is_v8_owned(action.id) and rounds > 0 and full_light:
            from adventure.district_timed_light import elapse_owned_light
            visual = mandatory(action.requires, lambda value:
                isinstance(value, c8.VisualWitness) and value.value)
            elapse_owned_light(work.state, rounds, work.rng, visual=visual, program=self.program, work=work)
        else:
            super()._elapse_action(work, action)

    def _resolve_encounter(self, work, encounter_id, method, *, preserve_outcomes=False):
        state = work.state
        encounter = self.encounters[encounter_id]
        state.encounters[encounter_id] = method
        if self._is_v8_owned(encounter_id):
            # Peaceful agreement cannot revive actual dead/unconscious/departed
            # actors. Departure changes only an actor who is actually alive.
            if method == 'departed':
                for member in encounter.combatants:
                    if state.actor_outcomes[member.actor] == 'alive':
                        state.actor_outcomes[member.actor] = 'departed'
            mapping = encounter.resolution_reward_variants
            if mapping and method not in mapping:
                from adventure.district import IntentError
                raise IntentError('encounter_reward_method_missing')
            variant = mapping[method] if mapping else encounter.reward_variant
        else:
            if method in {'peaceful', 'departed'} and not preserve_outcomes:
                for member in encounter.combatants:
                    state.actor_outcomes[member.actor] = 'alive' if method == 'peaceful' else 'departed'
            variant = encounter.reward_variant
        self._reward(state, encounter.reward_event, variant)

    def _guard(self, action, state, *, callback=False):
        from adventure.district import IntentError
        super()._guard(action, state, callback=callback)
        if self._is_v8_owned(action.id) and action.speaker is not None:
            actor = self.actors.get(action.speaker)
            if actor is None or actor.location != state.location or state.actor_outcomes.get(actor.id) != 'alive':
                raise IntentError('speaker_unavailable')

    def _preflight(self, result, state, *, combat=False):
        from adventure.district import IntentError
        for effect in result.effects:
            if isinstance(effect, c8.RevealLocation):
                if effect.location not in self.locations or not self._is_v8_owned(effect.location):
                    raise IntentError('owned_known_location_required')
            if isinstance(effect, c.InspectCache) and not cache_container_open(self.caches[effect.cache], state):
                raise IntentError('cache_container_closed')
        return super()._preflight(result, state, combat=combat)

    def _effects(self, work, result, hero):
        for effect in result.effects:
            if isinstance(effect, c8.RevealLocation):
                work.state.known_locations.add(effect.location)
            elif isinstance(effect, c.ResolveEncounter):
                self._resolve_encounter(work, effect.encounter, effect.method)
            else:
                super()._effects(work, c8.Result(effects=[effect]), hero)
