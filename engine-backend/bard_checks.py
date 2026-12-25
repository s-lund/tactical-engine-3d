"""Bardic Inspiration / Cutting Words, Classes, SRD_CC_v5.2.pdf; see NOTICE.

Use the existing deterministic optional-check transaction. A pending decision
commits no roll consequences; answers replay against the same RNG state.
"""
from dataclasses import replace
from srd.feature_rules import incapacitated, is_subclass


def inspired(actor):
    return actor is not None and actor.controller == 'player' and 'bardic_inspiration' in actor.conditions


def lore_ready(actor):
    return (is_subclass(actor, 'bard', 'college_of_lore') and not incapacitated(actor)
            and actor.controller == 'player' and actor.reaction_available
            and actor.feature_uses.get('bardic', 0) > 0)


def dark_ones_own_luck_ready(actor):
    """Warlock → Fiend Patron → Level 6: Dark One's Own Luck, rules/SRD_CC_v5.2.pdf p. 76."""
    return (actor is not None and actor.controller == 'player' and actor.hp > 0
            and not incapacitated(actor)
            and is_subclass(actor, 'warlock', 'fiend_patron')
            and actor.class_level >= 6
            and actor.feature_uses.get('dark_ones_own_luck', 0) > 0)


def dark_ones_own_luck(dice, actor, result):
    if not dark_ones_own_luck_ready(actor) or result.success or not result.d20 or result.dc is None:
        return result
    rem = actor.feature_uses.get('dark_ones_own_luck', 0)
    if not ask(actor, ('dark_ones_own_luck', result), "Dark One's Own Luck",
               f"{actor.name}: failed test ({result.total} vs DC {result.dc}). Spend 1 Dark One's Own Luck ({rem} left) to add 1d10?",
               'dark_ones_own_luck'):
        return result
    bonus = dice.roll(1, 10)
    actor.feature_uses['dark_ones_own_luck'] = max(0, rem - 1)
    total = result.total + bonus
    adjusted = replace(result, total=total, success=total >= result.dc)
    from tactical_checks import _checks
    ctx = _checks.get()
    if ctx is not None:
        host = ctx['host']
        text = f"{actor.name} invokes Dark One's Own Luck: +{bonus}, total {total} vs DC {result.dc}."
        if hasattr(host, 'game'):
            host._note_learned(text)
        else:
            host._push_log('check', actor=actor.name, text=text)
    return adjusted


def finish_save(dice, actor, result):
    result = inspire(dice, actor, result)
    return dark_ones_own_luck(dice, actor, result)


def ask(actor, signature, label, detail, kind):
    from tactical_checks import _checks, AwaitCheck
    context = _checks.get()
    if context is None:
        return False
    signature = (actor.id, kind, signature)
    index = context['index']
    if index == len(context['answers']):
        raise AwaitCheck(actor, signature, label=label, detail=detail, kind=kind)
    previous, choice = context['answers'][index]
    if previous != signature:
        raise ValueError('The pending roll has changed.')
    context['index'] += 1
    return choice == 'use'


def inspire(dice, actor, result):
    if not inspired(actor) or result.success or not result.d20:
        return result
    die = int((actor.spell_modifiers.get('bardic_meta') or {}).get('die', 6))
    if not ask(actor, result, 'Bardic Inspiration',
               f'{actor.name}: failed D20 Test ({result.total} vs {result.dc}). Roll your 1d{die} Inspiration die? It is spent even if the test still fails.',
               'bardic_inspiration'):
        return result
    bonus = dice.roll(1, die)
    actor.conditions.remove('bardic_inspiration')
    actor.timed_conditions.pop('bardic_inspiration', None)
    actor.spell_modifiers.pop('bardic_meta', None)
    return replace(result, total=result.total + bonus, success=result.total + bonus >= result.dc)


def cutters(actor):
    from tactical_checks import _checks, _game
    from srd.grapple import distance
    from srd.hide import observer_can_see, would_have_los
    context = _checks.get()
    if context is None or actor is None:
        return []
    host = context['host']
    roster = host._resource_units() if hasattr(host, 'game') else _game(host).units
    return [bard for bard in sorted(roster.values(), key=lambda u: u.id)
            if lore_ready(bard) and distance(bard, actor) <= 12
            and 'blinded' not in bard.conditions and observer_can_see(bard, actor, roster.values())
            and (bard.id == actor.id or would_have_los(bard, actor, roster.values()))]


def cut(dice, actor, value, signature, label, *, threshold=None):
    from srd.c5_classes import bardic_inspiration_die
    for bard in cutters(actor):
        if threshold is not None and value < threshold:
            break
        die = bardic_inspiration_die(bard.class_level)
        if ask(bard, (actor.id, signature, value), 'Cutting Words',
               f'{actor.name}: {label} {value}. Spend a Reaction and one Bardic Inspiration use to subtract 1d{die}?', 'cutting_words'):
            bard.reaction_available = False
            bard.feature_uses['bardic'] -= 1
            rolled = dice.roll(1, die)
            value -= rolled
            from tactical_checks import _checks
            host = _checks.get()['host']
            text = f'{bard.name} uses Cutting Words: −{rolled} to {actor.name}’s {label}; result {max(0,value)}.'
            if hasattr(host, 'game'):
                host._note_learned(text)
            else:
                host._push_log('check', actor=bard.name, target=actor.name, text=text)
    return value


def finish_ability(dice, actor, result):
    result = inspire(dice, actor, result)
    result = dark_ones_own_luck(dice, actor, result)
    if result.success and result.d20 and result.dc is not None:
        total = cut(dice, actor, result.total, result, 'successful ability check', threshold=result.dc)
        result = replace(result, total=total, success=total >= result.dc)
    return result


def finish_attack(dice, actor, result, *, damage_dice, damage_die, damage_modifier, auto_crit=False, gwf=False, critical_threshold=20, defer_damage=False):
    from srd.saves import SaveResult
    if result.outcome == 'miss':
        proxy = SaveResult(result.d20, result.d20_other, 0, 0, result.d20_total,
            result.target_ac, False, 'attack', result.advantage, result.disadvantage)
        adjusted = inspire(dice, actor, proxy)
        if adjusted != proxy:
            hit = result.d20 != 1 and adjusted.success
            faces = tuple(dice.roll_faces(damage_dice * (2 if auto_crit else 1), damage_die)) if hit and not defer_damage else ()
            if gwf:
                faces = tuple(max(3, face) for face in faces)
            result = replace(result, d20_total=adjusted.total, outcome='hit' if hit else 'miss',
                critical=hit and auto_crit, damage=max(0, sum(faces) + damage_modifier) if hit and not defer_damage else 0, damage_faces=faces,
                deferred_damage=(damage_dice, damage_die, damage_modifier, gwf) if hit and defer_damage else None)
    if result.outcome == 'hit':
        total = cut(dice, actor, result.d20_total, result, 'successful attack', threshold=None if result.d20 >= critical_threshold else result.target_ac)
        # A critical cannot become a miss merely by subtracting from the total.
        hit = result.d20 >= critical_threshold or total >= result.target_ac
        result = replace(result, d20_total=total, outcome='hit' if hit else 'miss',
            damage=result.damage if hit else 0, damage_faces=result.damage_faces if hit else ())
    return result
