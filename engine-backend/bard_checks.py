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
    host = ctx.get('host') if ctx is not None else None
    if host is not None:
        text = f"{actor.name} invokes Dark One's Own Luck: +{bonus}, total {total} vs DC {result.dc}."
        if hasattr(host, 'game'):
            host._note_learned(text)
        else:
            host._push_log('check', actor=actor.name, text=text)
    return adjusted


def peerless_skill_ready(actor):
    """Bard → College of Lore → Level 14: Peerless Skill, rules/SRD_CC_v5.2.pdf p. 35."""
    return (actor is not None and actor.controller == 'player' and actor.hp > 0
            and not incapacitated(actor)
            and is_subclass(actor, 'bard', 'college_of_lore')
            and actor.class_level >= 14
            and actor.feature_uses.get('bardic', 0) > 0)


def disciplined_survivor_ready(actor):
    """Monk → Level 14: Disciplined Survivor, rules/SRD_CC_v5.2.pdf p. 51."""
    from srd.c5_tier4 import has_disciplined_survivor
    return (actor is not None and actor.controller == 'player' and actor.hp > 0
            and not incapacitated(actor)
            and has_disciplined_survivor(actor)
            and actor.feature_uses.get('focus_points', 0) >= 1)


def stroke_of_luck_ready(actor):
    """Rogue → Level 20: Stroke of Luck, rules/SRD_CC_v5.2.pdf p. 63."""
    from srd.c5_tier4 import has_stroke_of_luck
    return (actor is not None and actor.controller == 'player' and actor.hp > 0
            and not incapacitated(actor)
            and has_stroke_of_luck(actor)
            and actor.feature_uses.get('stroke_of_luck', 0) > 0)


def combat_prowess_ready(actor):
    """Epic Boon: Boon of Combat Prowess (p. 88) — miss becomes hit, 1/turn."""
    from srd.epic_boons import combat_prowess_ready as _epic_cp_ready
    return _epic_cp_ready(actor)


def boon_of_fate_ready(actor):
    """Epic Boon: Boon of Fate (p. 88) — ±2d4 to D20 Test within 60 ft, 1/Init or SR/LR."""
    from srd.epic_boons import boon_of_fate_ready as _epic_bof_ready
    return _epic_bof_ready(actor)


def tier4_optional_check_ready(actor):
    return (
        peerless_skill_ready(actor)
        or disciplined_survivor_ready(actor)
        or stroke_of_luck_ready(actor)
        or combat_prowess_ready(actor)
        or boon_of_fate_ready(actor)
    )


def _log_check_text(actor, text):
    from tactical_checks import _checks
    ctx = _checks.get()
    host = ctx.get('host') if ctx is not None else None
    if host is not None:
        if hasattr(host, 'game'):
            host._note_learned(text)
        else:
            host._push_log('check', actor=actor.name, text=text)


def peerless_skill(dice, actor, result):
    """Lore Bard L14 Peerless Skill: roll BI on failed check/attack; unspent if still fails."""
    if not peerless_skill_ready(actor) or result.success or not result.d20 or result.dc is None:
        return result
    from srd.c5_classes import bardic_inspiration_die
    die = bardic_inspiration_die(actor.class_level)
    if not ask(actor, ('peerless_skill', result), 'Peerless Skill',
               f'{actor.name}: failed test ({result.total} vs {result.dc}). Roll 1d{die} Bardic Inspiration? Only spent if the roll turns into a success.',
               'bardic_inspiration'):
        return result
    bonus = dice.roll(1, die)
    total = result.total + bonus
    succeeded = total >= result.dc
    if succeeded:
        actor.feature_uses['bardic'] = max(0, actor.feature_uses.get('bardic', 0) - 1)
    _log_check_text(actor, f'{actor.name} uses Peerless Skill: +{bonus}, total {total} vs {result.dc} ({"success — 1 BI spent" if succeeded else "still failed — BI not expended"}).')
    return replace(result, total=total, success=succeeded)


def disciplined_survivor_reroll(dice, actor, result):
    """Monk L14 Disciplined Survivor: spend 1 Focus Point to reroll a failed save."""
    if not disciplined_survivor_ready(actor) or result.success or not result.d20 or result.dc is None:
        return result
    rem = actor.feature_uses.get('focus_points', 0)
    if not ask(actor, ('disciplined_survivor', result), 'Disciplined Survivor',
               f'{actor.name}: failed {result.ability} save ({result.total} vs DC {result.dc}). Spend 1 Focus Point ({rem} left) to reroll?',
               'disciplined_survivor'):
        return result
    actor.feature_uses['focus_points'] = max(0, rem - 1)
    face = dice.d20()
    total = face + result.modifier + result.extra
    succeeded = total >= result.dc
    _log_check_text(actor, f'{actor.name} uses Disciplined Survivor (1 FP): rerolls d20={face}, total {total} vs DC {result.dc} ({"success" if succeeded else "failure"}).')
    return replace(result, d20=face, d20_other=None, total=total, success=succeeded)


def stroke_of_luck(dice, actor, result):
    """Rogue L20 Stroke of Luck (p. 63): 1/SR or LR turn failed D20 Test into a 20."""
    if not stroke_of_luck_ready(actor) or result.success or not result.d20 or result.dc is None:
        return result
    if not ask(actor, ('stroke_of_luck', result), 'Stroke of Luck',
               f'{actor.name}: failed test ({result.total} vs {result.dc}). Spend Stroke of Luck (1/Short or Long Rest) to turn the d20 roll into a 20?',
               'stroke_of_luck'):
        return result
    actor.feature_uses['stroke_of_luck'] = 0
    delta = 20 - result.d20
    total = result.total + delta
    succeeded = total >= result.dc or getattr(result, 'ability', '') == 'attack'
    _log_check_text(actor, f'{actor.name} invokes Stroke of Luck: d20 becomes 20 (total {total} vs {result.dc})!')
    return replace(result, d20=20, total=total, success=succeeded)


def boon_of_fate_bonus(dice, actor, result, *, kind='save'):
    """Epic Boon: Boon of Fate (p. 88) — ally/self within 60 ft adds +2d4 when it can flip a failure."""
    if result.success or not result.d20 or result.dc is None or actor is None:
        return result
    from srd.epic_boons import boon_of_fate_can_flip
    from tactical_checks import _checks, _game
    ctx = _checks.get()
    host = ctx.get('host') if ctx is not None else None
    if host is None:
        return result
    roster = host._resource_units() if hasattr(host, 'game') else _game(host).units
    helpers = [
        u for u in sorted(roster.values(), key=lambda x: x.id)
        if boon_of_fate_can_flip(
            actor, u,
            succeeded=False, total=result.total, target=result.dc,
            d20=result.d20, kind=kind,
        ) == 'bonus'
    ]
    for helper in helpers:
        if ask(helper, ('boon_of_fate', actor.id, result), 'Boon of Fate',
               f'{actor.name}: failed D20 Test ({result.total} vs {result.dc}). Spend Boon of Fate to add +2d4?',
               'boon_of_fate'):
            helper.feature_uses['boon_of_fate'] = 0
            bonus = dice.roll(2, 4)
            total = result.total + bonus
            _log_check_text(helper, f'{helper.name} invokes Boon of Fate on {actor.name}: +{bonus}, total {total} vs {result.dc}!')
            return replace(result, total=total, success=total >= result.dc)
    return result


def boon_of_fate_penalty(dice, actor, result, *, kind='save', critical=False, critical_threshold=20, label='D20 Test'):
    """Epic Boon: Boon of Fate (p. 88) — subtract 2d4 from an enemy's successful D20 Test within 60 ft."""
    if not result.success or not result.d20 or result.dc is None or actor is None:
        return result
    from srd.epic_boons import boon_of_fate_can_flip
    from tactical_checks import _checks, _game
    ctx = _checks.get()
    host = ctx.get('host') if ctx is not None else None
    if host is None:
        return result
    roster = host._resource_units() if hasattr(host, 'game') else _game(host).units
    helpers = [
        u for u in sorted(roster.values(), key=lambda x: x.id)
        if boon_of_fate_can_flip(
            actor, u,
            succeeded=True, total=result.total, target=result.dc,
            d20=result.d20, kind=kind,
            critical=critical, critical_threshold=critical_threshold,
        ) == 'penalty'
    ]
    for helper in helpers:
        if ask(helper, ('boon_of_fate_penalty', actor.id, result), 'Boon of Fate',
               f'{actor.name}: succeeded on {label} ({result.total} vs {result.dc}). Spend Boon of Fate to subtract 2d4?',
               'boon_of_fate'):
            helper.feature_uses['boon_of_fate'] = 0
            penalty = dice.roll(2, 4)
            total = result.total - penalty
            succeeded = total >= result.dc
            _log_check_text(helper, f'{helper.name} invokes Boon of Fate against {actor.name}: −{penalty}, total {total} vs {result.dc}!')
            return replace(result, total=total, success=succeeded)
    return result


def finish_save(dice, actor, result):
    save_kind = 'death' if getattr(result, 'ability', '') == 'death' else 'save'
    result = inspire(dice, actor, result)
    result = dark_ones_own_luck(dice, actor, result)
    result = disciplined_survivor_reroll(dice, actor, result)
    result = boon_of_fate_bonus(dice, actor, result, kind=save_kind)
    result = stroke_of_luck(dice, actor, result)
    if result.success and result.d20 and result.dc is not None:
        result = boon_of_fate_penalty(dice, actor, result, kind=save_kind, label=f'{getattr(result, "ability", "")} save'.strip() or 'saving throw')
    return result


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
            from srd.epic_boons import end_merge_with_shadows
            end_merge_with_shadows(bard, log_fn=lambda msg: _log_check_text(bard, msg), reason='Reaction')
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
    result = peerless_skill(dice, actor, result)
    result = dark_ones_own_luck(dice, actor, result)
    result = boon_of_fate_bonus(dice, actor, result, kind='check')
    result = stroke_of_luck(dice, actor, result)
    if result.success and result.d20 and result.dc is not None:
        result = boon_of_fate_penalty(dice, actor, result, kind='check', label='ability check')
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
        if not adjusted.success:
            adjusted = peerless_skill(dice, actor, adjusted)
        if not adjusted.success:
            adjusted = boon_of_fate_bonus(dice, actor, adjusted, kind='attack')
        if not adjusted.success:
            adjusted = stroke_of_luck(dice, actor, adjusted)
        if adjusted != proxy:
            hit = (adjusted.d20 == 20) or (result.d20 != 1 and adjusted.success)
            is_crit = hit and (adjusted.d20 >= critical_threshold or auto_crit)
            faces = tuple(dice.roll_faces(damage_dice * (2 if is_crit else 1), damage_die)) if hit and not defer_damage else ()
            if gwf:
                faces = tuple(max(3, face) for face in faces)
            result = replace(result, d20=adjusted.d20, d20_total=adjusted.total, outcome='hit' if hit else 'miss',
                critical=is_crit, damage=max(0, sum(faces) + damage_modifier) if hit and not defer_damage else 0, damage_faces=faces,
                deferred_damage=(damage_dice, damage_die, damage_modifier, gwf) if hit and defer_damage else None)
    if result.outcome == 'hit':
        hit_proxy = SaveResult(result.d20, result.d20_other, 0, 0, result.d20_total,
            result.target_ac, True, 'attack', result.advantage, result.disadvantage)
        penalized = boon_of_fate_penalty(
            dice, actor, hit_proxy, kind='attack',
            critical=result.critical, critical_threshold=critical_threshold,
            label='attack roll',
        )
        if penalized != hit_proxy:
            hit = result.d20 >= critical_threshold or penalized.total >= result.target_ac
            result = replace(result, d20_total=penalized.total, outcome='hit' if hit else 'miss',
                damage=result.damage if hit else 0, damage_faces=result.damage_faces if hit else (),
                deferred_damage=result.deferred_damage if hit else None)
    if result.outcome == 'hit':
        total = cut(dice, actor, result.d20_total, result, 'successful attack', threshold=None if result.d20 >= critical_threshold else result.target_ac)
        # A critical cannot become a miss merely by subtracting from the total.
        hit = result.d20 >= critical_threshold or total >= result.target_ac
        result = replace(result, d20_total=total, outcome='hit' if hit else 'miss',
            damage=result.damage if hit else 0, damage_faces=result.damage_faces if hit else (),
            deferred_damage=result.deferred_damage if hit else None)
    # Feats → Epic Boon Feats → Boon of Combat Prowess (p. 88) runs AFTER Cutting Words /
    # penalties so it can rescue a downgraded miss and can never be reverted to a miss.
    if result.outcome == 'miss' and combat_prowess_ready(actor):
        if ask(actor, ('boon_of_combat_prowess', result), 'Boon of Combat Prowess',
               f'{actor.name}: attack ({result.d20_total} vs AC {result.target_ac}) missed. Use Boon of Combat Prowess (1/turn) to hit instead?',
               'boon_of_combat_prowess'):
            actor.feature_uses['combat_prowess_used'] = 1
            faces = tuple(dice.roll_faces(damage_dice * (2 if auto_crit else 1), damage_die)) if not defer_damage else ()
            if gwf:
                faces = tuple(max(3, face) for face in faces)
            _log_check_text(actor, f'{actor.name} uses Boon of Combat Prowess: missed attack hits instead!')
            result = replace(result, outcome='hit', critical=auto_crit,
                damage=max(0, sum(faces) + damage_modifier) if not defer_damage else 0, damage_faces=faces,
                deferred_damage=(damage_dice, damage_die, damage_modifier, gwf) if defer_damage else None)
    return result
