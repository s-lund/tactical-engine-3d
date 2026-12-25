"""Full-duration owned light through actual round ticks, without resource copies.

Existing light, eligibility and timed-effect services; see repository NOTICE.
"""
from adventure import district_services as services
from srd.carried_light import projection


def _portable_quiescent_interval(state, rounds, rng, *, after_interval, program, work):
    """Prove that every intermediate light/eligibility read stays unchanged.

    This selects the existing bulk service, not a replacement clock or Native
    phase. Uncertain effects/frames and any normalization retain the old loop.
    """
    from adventure.district import Work
    if (type(rounds) is not int or rounds <= 1 or after_interval is not None
            or program is None or type(work) is not Work or work.state is not state or work.rng is not rng
            or work.game is not None or work.revival_game is not None or work.revived_this_intent
            or state.mode != 'explore' or state.active_encounter is not None
            or state.location in state.scene_positions
            or any(row.location == state.location for row in program.measured_scenes)
            or any(row.burning is not None for row in state.authored_objects.values())
            or any(row.hp > 0 for row in state.monster_webs.values())):
        return False
    from game_botanical_scene_elapsed import current_native_elapsed
    native = current_native_elapsed(state, rng)
    if (native is None or native.work is not work or native.program is not program
            or native.current_game is not None or native.combat is not None
            or native.processing or native.interval is not None or native.timer_frames
            or native.turn is not None or native.round_end is not None or native.consumed_phases
            or native.combat_start is not None or native.combat_action is not None):
        return False
    native._identity()
    units = [*state.party.units.values(), *(unit for row in native.receipts.values()
             for unit in (*row.units, *row.dead_bodies))]
    if not state.party.units or any(
            unit.dead or unit.hp <= 0 or unit.conditions or unit.managed_conditions
            or unit.status_sources or unit.timed_conditions or unit.area_effects
            or unit.concentrating_ability or unit.concentration_rounds_left
            or unit.concentration_target_ids or unit.timed_spell_modifiers
            or unit.sacred_weapon or unit.frightened_of or unit.wild_shape_backup
            or unit.movement_mode != 'ground' or unit.flight_altitude_feet
            or unit.spiritual_weapon_x is not None or unit.spiritual_weapon_y is not None
            for unit in units):
        return False
    for record in state.party.records.values():
        copied = record.model_copy(deep=True)
        light = projection(copied)
        if copied != record:
            return False
        item = record.light_state.get('lit')
        # Even a nonselected lamp must not expire/normalize equipment midway.
        # Exact-final expiry also keeps the original, already tested path.
        if item and (not light or record.light_state.get('fuel', {}).get(item, 0) <= rounds):
            return False
    return True


def elapse_owned_light(state, rounds, rng, *, after_interval=None, visual=False, program=None, work=None):
    from adventure.district import IntentError
    if not services.has_light(state, rounds):
        raise IntentError('insufficient_carried_light')
    if _portable_quiescent_interval(state, rounds, rng, after_interval=after_interval,
                                    program=program, work=work):
        if visual and not any(services.eligible(state, key, visual=True) for key in state.party.units):
            raise IntentError('no_visual_inspector')
        services.elapse(state, rounds, rng, program=program, work=work)
        return
    from adventure.district_w4 import unit_magical_light_rounds
    for _ in range(rounds):
        # These IDs are interval evidence, never light or resource grants.
        bearers = [key for key, record in state.party.records.items()
            if services.eligible(state, key) and not state.party.units[key].wild_shape_backup
            and (
                (projection(record.model_copy(deep=True))
                 and record.light_state.get('fuel', {}).get(record.light_state.get('lit'), 0) >= 1)
                or unit_magical_light_rounds(state.party.units[key]) >= 1
            )]
        if not bearers:
            raise IntentError('insufficient_carried_light')
        if visual and not any(services.eligible(state, key, visual=True) for key in state.party.units):
            raise IntentError('no_visual_inspector')
        services.elapse(state, 1, rng, program=program, work=work)
        if after_interval is not None:
            after_interval()
        # Exact fuel may expire at this interval's end. Becoming ineligible
        # during its actual timed damage is not full-duration owned light.
        if not any(services.eligible(state, key) and not state.party.units[key].wild_shape_backup for key in bearers):
            raise IntentError('insufficient_carried_light')
        if visual and not any(services.eligible(state, key, visual=True) for key in state.party.units):
            raise IntentError('no_visual_inspector')
