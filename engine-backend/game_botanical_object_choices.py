"""Available quiet Attack or Magic intents against actual measured objects."""
from adventure import candidate_v6 as c6, district_services as services
from game_authored_object_measured import measured_object_attack_geometry
from game_monster_web import MonsterWebObject
from srd.abilities import get_ability, granted_ability_ids_for, legal_targets


def _held_attack(game, actor, target, *, unarmed=False):
    try:
        game._check_object_projection(target)
        profile = game._held_object_profile(actor, target, unarmed=unarmed)
        measured_object_attack_geometry(game, actor, target, profile)
    except ValueError as exc:
        if str(exc) not in {
            'actual_held_weapon_required', 'cabinet_suitable_held_melee_weapon_required',
            'specialized_unarmed_profile_requires_released_hook', 'object_attack_range_or_clear_path',
        }:
            raise
        return None
    if unarmed:
        return ('Unarmed Strike', c6.UnarmedStrike(kind='unarmed'))
    return (actor.attack_name, c6.HeldWeapon(kind='held_weapon', attack_id=None))


def _fire_bolt(game, actor, target):
    if 'fire_bolt' not in granted_ability_ids_for(actor):
        return None
    spell = get_ability('fire_bolt')
    # The server starts this operation with a fresh ordinary Action. Preview
    # the same components and casting availability without mutating the hero.
    preview = actor.model_copy(update={'action_available': True})
    if not game._ability_enablement(preview, spell, game.units.values())[0]:
        return None
    if not any(row is target for row in legal_targets(actor,
            game._effective_ability(actor, spell), game.units.values(),
            botanical_context=game.botanical_context)):
        return None
    return (spell.label, c6.ObjectSpell(kind='spell', ability_id=spell.id, slot_level=0))


def object_attack_choices(execution):
    from adventure.district import IntentError
    from game_botanical_quiet_movement import QuietObjectAttack

    session, state, game, actor = execution.session, execution.state, execution.game, execution.actor
    if not services.eligible(state, actor.id):
        return ()
    choices = []
    for action in session.actions.values():
        operation = getattr(action.resolution, 'operation', None)
        if (not isinstance(operation, (c6.DamageAuthoredObject, c6.FreeRetainedWeb))
                or action.location != state.location):
            continue
        try:
            session._guard(action, state)
        except IntentError:
            continue
        if isinstance(operation, c6.DamageAuthoredObject):
            targets = (game.units[operation.object],)
        else:
            targets = tuple(game.units[key] for key, row in state.monster_webs.items()
                            if row.hp > 0 and row.location == state.location
                            and row.encounter == operation.encounter)
        for target in targets:
            attacks = [_held_attack(game, actor, target)]
            web = type(target) is MonsterWebObject
            if web:
                attacks.extend((_held_attack(game, actor, target, unarmed=True),
                                _fire_bolt(game, actor, target)))
            for attack in attacks:
                if attack is None:
                    continue
                label, profile = attack
                choices.append(QuietObjectAttack(action=action.id, label=label, target=target.id,
                    operation=c6.HeroOperationIntent(hero_id=actor.id,
                        object_id=target.id if web else None, attack=profile)))
    return tuple(choices)
