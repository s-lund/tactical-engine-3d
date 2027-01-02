"""Optional Tactical Mind, Fighter, rules/SRD_CC_v5.2.pdf; see NOTICE.

Authored actions have synchronous check consumers. A failed check suspends the
whole in-memory action before committing consequences. Resume evaluates the same
action from its copied pre-action state (including RNG), with recorded answers.
No frames, callbacks, external writes or fresh d20s are retained. This is scoped
to check-producing intents; stash/persistence actions never enter this runner.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from fast_copy import deepcopy
from dataclasses import replace
from functools import wraps

from models import DecisionOption
from srd.classes import kit_of_kind
from srd.feature_rules import incapacitated


_checks = ContextVar('tactical_checks', default=None)


def eligible(actor):
    return (actor.controller == 'player' and actor.hp > 0 and not incapacitated(actor)
            and kit_of_kind(actor.kind, actor.class_kit) == 'fighter'
            and actor.class_level >= 2 and actor.feature_uses.get('second_wind', 0) > 0)


class AwaitCheck(Exception):
    def __init__(self, actor, result, *, label=None, detail=None, kind=None):
        self.actor, self.result = actor, result
        self.label, self.detail, self.kind = label, detail, kind


def finish_check(dice, actor, result):
    """Only rolled, failed ability checks can trigger; never attacks or saves."""
    from bard_checks import finish_ability
    result = finish_ability(dice, actor, result)
    context = _checks.get()
    if context is None or result.success or not result.d20 or not eligible(actor):
        return result
    signature = (actor.id, result)
    index = context['index']
    if index == len(context['answers']):
        raise AwaitCheck(actor, result)
    previous, choice = context['answers'][index]
    if previous != signature:
        raise ValueError('The pending ability check has changed.')
    context['index'] += 1
    if choice == 'skip':
        return result
    bonus = dice.roll(1, 10)
    adjusted = replace(result, total=result.total + bonus,
                       modifier=result.modifier + bonus, extra_bonus=result.extra_bonus + bonus,
                       success=result.total + bonus >= result.dc)
    if adjusted.success:
        actor.feature_uses['second_wind'] -= 1
    text = (f'{actor.name} uses Tactical Mind: +{bonus}, total {adjusted.total} vs DC {result.dc}. '
            + ('One Second Wind use spent.' if adjusted.success else 'Still failed; no Second Wind use spent.'))
    host = context['host']
    if hasattr(host, 'game'):
        host._note_learned(text)
    else:
        host._push_log('check', actor=actor.name, text=text)
    return adjusted


def _game(host):
    return getattr(host, 'game', host)


def _restore(host, state):
    from game_c5_revivify_inventory_delta import preflight_revival_restore, rebind_revival_after_restore
    preflight_revival_restore(_game(host), state)
    # Keep the arena object shared by Runtime and WorldSession intact.
    arena = getattr(host, 'game', None)
    host.__dict__.clear()
    host.__dict__.update(deepcopy(state))
    if arena is not None:
        arena.__dict__.clear()
        arena.__dict__.update(host.game.__dict__)
        host.game = arena
    rebind_revival_after_restore(_game(host))


_PLACEMENT = ('facing', 'flight_altitude_feet', 'movement_mode')


def _placement(unit):
    return (unit.position.model_copy(), *(getattr(unit, name) for name in _PLACEMENT))


def _place(unit, placement):
    unit.position = placement[0].model_copy()
    for name, value in zip(_PLACEMENT, placement[1:]):
        setattr(unit, name, value)


@contextmanager
def shown_after_move(game):
    """Project a suspended settle_move with its walkers where their move ended."""
    moved = (getattr(game, '_tactical_resume', None) or {}).get('moved') or {}
    kept = {unit_id: _placement(game.units[unit_id]) for unit_id in moved if unit_id in game.units}
    try:
        for unit_id in kept:
            _place(game.units[unit_id], moved[unit_id])
        yield
    finally:
        for unit_id, placement in kept.items():
            _place(game.units[unit_id], placement)


def optional_checks(method):
    @wraps(method)
    def wrapped(host, action):
        resume = getattr(host, '_tactical_resume', None)
        if resume is not None:
            pending = _game(host).pending_decision
            if action.type != 'decide':
                raise ValueError(f'Resolve {pending.label if pending else "the pending roll"} before continuing.')
            if pending is None or action.decision_id != pending.id:
                raise ValueError('That decision is no longer pending.')
            custom = resume.get('custom', False)
            if custom:
                if action.option_id not in {o.id for o in pending.options}:
                    raise ValueError('Choose an offered option.')
                limits = {a.unit_id: a.maximum for a in pending.allocations}
                if (set(action.allocations) - set(limits)
                        or any(v < 0 or v > limits[k] for k, v in action.allocations.items())
                        or sum(action.allocations.values()) > pending.pool
                        or action.option_id != 'skip' and pending.allocations and not sum(action.allocations.values())
                        or action.option_id == 'skip' and action.allocations):
                    raise ValueError('Choose within the offered limits.')
            elif action.option_id not in {'use', 'skip'} or action.allocations:
                raise ValueError('Choose Use or Skip without allocations.')
            roster = host._resource_units() if hasattr(host, 'game') else host.units
            if action.option_id == 'use' and resume.get('kind', 'tactical_mind') == 'tactical_mind' and not eligible(roster[pending.unit_id]):
                raise ValueError('Second Wind is no longer available.')
            original = deepcopy(host.__dict__)
            from game_c5_revivify_inventory_delta import capture_revival_replay_snapshot
            capture_revival_replay_snapshot(_game(host), original)
            sequence = _game(host)._decision_seq
            baseline = resume['baseline']
            answer = (action.option_id, dict(action.allocations)) if custom else action.option_id
            answers = [*resume['answers'], (resume['signature'], answer)]
            action = resume['action']
            _restore(host, baseline)
            _game(host)._decision_seq = sequence
        else:
            # World owns a combat action's aftermath; let its GameSession wrap
            # combat checks, and preserve the established world synchronization.
            world = hasattr(host, 'game')
            allowed = (world and host.mode == 'explore' and action.type == 'world'
                       and not action.action_id.startswith(('gear:', 'stash:', 'short-rest:'))
                       or not world and action.type in {'hide', 'search', 'cast', 'attack', 'end_turn', 'settle_combat', 'settle_move', 'move', 'decide', 'confirm_deployment', 'initiative_order'})
            if _checks.get() is not None or not allowed:
                return method(host, action)
            roster = host._resource_units() if world else host.units
            from bard_checks import inspired, lore_ready, dark_ones_own_luck_ready, tier4_optional_check_ready
            from feature_choices import eligible as feature_eligible
            from srd.c5_tier4 import TIER4_CHOICE_IDS
            from srd.spells_l4_l6 import collect_id_set as _l4_l6_id_set
            from srd.spells_l7_l9 import L7_L9_CHOICE_IDS
            spell_choice = action.type == 'cast' and (
                action.ability_id in {
                'fireball', 'command', 'alter_self', 'alter_self_change', 'turn_undead', 'sorcerous_burst',
                'lesser_restoration', 'enhance_ability', 'calm_emotions', 'enlarge_reduce',
                'resistance', 'heat_metal', 'suggestion', 'parley_beasts',
                'prestidigitation', 'druidcraft', 'lands_aid', 'wild_companion',
                'create_or_destroy_water', 'gentle_repose', 'arcanists_magic_aura',
                'elementalism', 'minor_illusion', 'silent_image',
                'spirit_guardians', 'protection_from_energy', 'bestow_curse',
                'find_steed', 'font_of_inspiration', 'wild_resurgence_shape',
                'conjure_animals', 'wind_wall', 'animate_dead', 'magic_circle',
                'major_image', 'plant_growth', 'gaseous_form', 'remove_curse',
                'polymorph', 'dimension_door', 'fire_shield', 'wall_of_fire',
                'greater_restoration', 'wall_of_stone', 'summon_dragon', 'contagion',
                'wall_of_force', 'animate_objects', 'blade_barrier', 'freezing_sphere',
                'eyebite', 'eyebite_gaze', 'wall_of_thorns',
                'abjure_foes', 'brutal_strike', 'tactical_master',
                'divine_intervention', 'natural_recovery_cast',
                }
                or action.ability_id in TIER4_CHOICE_IDS
                or action.ability_id in _l4_l6_id_set("CHOICE_IDS")
                or action.ability_id in L7_L9_CHOICE_IDS
            )
            counterspell_ready = any(
                actor.controller == 'player' and actor.reaction_available
                and any(getattr(actor, f'spell_slots_{r}', 0) > 0 for r in (3, 4, 5, 6, 7, 8, 9))
                and 'counterspell' in actor.granted_abilities
                for actor in roster.values()
            )
            if not spell_choice and not counterspell_ready and not any(eligible(actor) or inspired(actor) or lore_ready(actor) or dark_ones_own_luck_ready(actor) or tier4_optional_check_ready(actor) or feature_eligible(actor) for actor in roster.values()):
                return method(host, action)
            baseline = deepcopy(host.__dict__)
            from game_c5_revivify_inventory_delta import capture_revival_replay_snapshot
            capture_revival_replay_snapshot(_game(host), baseline)
            original, answers = None, []
        token = _checks.set(dict(host=host, answers=answers, index=0))
        checks_reset = False
        try:
            rebind = getattr(host, '_rebind_burning_replay_rng', None)
            if rebind is not None:
                rebind()
            return method(host, action)
        except AwaitCheck as awaiting:
            _checks.reset(token)
            checks_reset = True
            sequence = _game(host)._decision_seq
            moved = ({u.id: _placement(u) for u in _game(host).units.values()}
                     if action.type == 'settle_move' else {})
            _restore(host, baseline)
            game = _game(host)
            game._decision_seq = sequence
            moved = {unit_id: placement for unit_id, placement in moved.items()
                     if unit_id in game.units and _placement(game.units[unit_id]) != placement}
            # A roll can interrupt another decision (Fast Hands, Shield, etc.).
            # Its original dialog lives in baseline and resumes with the action;
            # show the roll choice now instead of queuing it behind that dialog.
            game.pending_decision, game._decision_data = None, {}
            actor, result = awaiting.actor, awaiting.result
            if awaiting.kind:
                game._offer_decision(actor, awaiting.label, awaiting.detail,
                    kind=awaiting.kind, options=getattr(awaiting, 'options', [DecisionOption(id='use', label='Use')]),
                    allocations=getattr(awaiting, 'allocations', ()), pool=getattr(awaiting, 'pool', 0))
                game.pending_decision.icon = {
                    'sacred_damage': 'sacred_weapon',
                    'transmuted_spell': 'metamagic_transmuted',
                    'metamagic_targets': '',
                    'colossus_slayer': '',
                    'metamagic_seeking': 'metamagic_empowered',
                    'c5_sear': 'sear_undead',
                    'c5_burst_type': 'sorcerous_burst',
                    'c5_burst_extra': 'sorcerous_burst',
                    'wish_level': 'wish',
                    'wish_spell': 'wish',
                    'wish_target': 'wish',
                    'wish_aim': 'wish',
                    'dominate_monster_command': 'dominate_monster',
                    'prismatic_wall_strike': 'prismatic_wall',
                    'antipathy_sympathy_type': 'antipathy_sympathy',
                }.get(awaiting.kind, awaiting.kind)
                host._tactical_resume = dict(baseline=baseline, action=action.model_copy(deep=True),
                    answers=answers, signature=result, kind=awaiting.kind, custom=hasattr(awaiting, 'options'), moved=moved)
                return host.to_state()
            game._offer_decision(actor, 'Tactical Mind',
                f'{actor.name}: {result.skill.replace("_", " ").title()} failed '
                f'({result.total} vs DC {result.dc}). Add 1d10? '
                f'Second Wind: {actor.feature_uses["second_wind"]} remaining. '
                'A use is spent only if the check succeeds. Skip keeps the original failure.',
                kind='tactical_mind', options=[DecisionOption(id='use', label='Use')])
            game.pending_decision.icon = 'tactical_mind'
            host._tactical_resume = dict(baseline=baseline, action=action.model_copy(deep=True),
                answers=answers, signature=(actor.id, result), moved=moved)
            return host.to_state()
        except Exception:
            _restore(host, original if original is not None else baseline)
            raise
        finally:
            if not checks_reset:
                _checks.reset(token)
    return wrapped
