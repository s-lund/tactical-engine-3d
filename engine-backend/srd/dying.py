"""Dropping to 0 Hit Points / Unconscious, rules/SRD_CC_v5.2.pdf; NOTICE.

Only the zero-HP source is removed on healing; unrelated magical sleep survives.
Turn advancement, logs and combat settlement remain GameSession responsibilities.
"""
from models import Vec2
from srd.status import sync_status


def recover_consciousness(unit):
    if unit.hp <= 0 or unit.dead:
        return
    unit.death_successes = unit.death_failures = unit.recovery_rounds = 0
    unit.stable = False
    unit.status_sources = [e for e in unit.status_sources if e['spell'] != 'zero_hp']
    unit.conditions = [c for c in unit.conditions if c != 'downed']
    sync_status(unit)


def stabilize(unit, dice):
    unit.stable = True
    unit.death_successes = unit.death_failures = 0
    unit.recovery_rounds = dice.roll(1, 4) * 600


def mark_zero_hp(unit):
    if unit.hp > 0:
        return
    if unit.controller != 'player' or unit.hp_max <= 0:
        unit.dead = True
    if not any(e['spell'] == 'zero_hp' for e in unit.status_sources):
        unit.status_sources.append(dict(spell='zero_hp', source=unit.id,
            conditions=['unconscious'], side=unit.controller, rounds=0))
        unit.dropped_weapon = True
        unit.dropped_weapon_at = Vec2(x=unit.position.x, y=unit.position.y)
    for condition in ('prone', 'downed'):
        if condition not in unit.conditions:
            unit.conditions.append(condition)
    sync_status(unit)


def damage_at_zero(unit, *, hp_before, hp_damage, damage, critical=False):
    if unit.dead or damage <= 0:
        return
    if hp_before <= 0:
        unit.stable = False
        unit.recovery_rounds = 0
        unit.death_failures += 2 if critical else 1
        if damage >= unit.hp_max or unit.death_failures >= 3:
            unit.dead = True
    elif unit.hp <= 0 and hp_damage - hp_before >= unit.hp_max:
        unit.dead = True
    mark_zero_hp(unit)


def death_save(unit, dice):
    if unit.hp > 0 or unit.dead:
        return None
    mark_zero_hp(unit)
    if unit.dead:
        return 'dies'
    if unit.stable:
        unit.recovery_rounds = max(0, unit.recovery_rounds - 1)
        if not unit.recovery_rounds:
            if 'healing_blocked' in unit.conditions:
                return 'is Stable; Chill Touch prevents recovery'
            unit.hp = 1
            recover_consciousness(unit)
            return 'recovers 1 Hit Point'
        return 'is Stable'
    # Beacon of Hope p. 112 & Champion L18 Survivor (Defy Death) p. 49: Advantage on Death Saves.
    from srd.c5_tier4 import has_disciplined_survivor, has_survivor
    defy_death = has_survivor(unit)
    if 'beacon_of_hope' in unit.conditions or defy_death or 'foresight' in unit.conditions:
        face = max(dice.d20(), dice.d20())
    else:
        face = dice.d20()
    extra = dice.roll(1, 4) if 'blessed' in unit.conditions else 0
    if 'bane' in unit.conditions:
        extra -= dice.roll(1, 4)
    # Monk L14 Disciplined Survivor (p. 51): proficiency in all saving throws including Death Saves.
    if has_disciplined_survivor(unit):
        extra += unit.proficiency_bonus
    # Periapt of Wound Closure (SRD 5.2.1 p. 234): roll of 9 or lower becomes 10.
    from srd.magic_items import unit_magic_meta
    if unit_magic_meta(unit).get('death_save_floor', 0) >= 10 and face < 10:
        face = 10
    # Defy Death (p. 49): rolling 18–20 on a Death Saving Throw counts as rolling a 20.
    if face == 20 or (defy_death and face >= 18):
        if 'healing_blocked' in unit.conditions:
            return f'rolls {face} on a death save; Chill Touch prevents regaining Hit Points'
        unit.hp = 1
        recover_consciousness(unit)
        return (f'rolls {face} (Defy Death → 20) on a death save and regains 1 Hit Point'
                if face < 20 else 'rolls 20 on a death save and regains 1 Hit Point')
    if face + extra < 10:
        from bard_checks import finish_save
        from srd.saves import SaveResult
        result = finish_save(dice, unit, SaveResult(face, None, 0, extra, face+extra, 10, False, 'death', False, False))
        extra = result.total - face
        if result.d20 == 20 or (defy_death and result.d20 >= 18):
            if 'healing_blocked' not in unit.conditions:
                unit.hp = 1
                recover_consciousness(unit)
                return f'turns death save into {result.d20} and regains 1 Hit Point'
    if face == 1 or face + extra < 10:
        unit.death_failures += 2 if face == 1 else 1
    else:
        unit.death_successes += 1
    if unit.death_failures >= 3:
        unit.dead = True
    elif unit.death_successes >= 3:
        stabilize(unit, dice)
    outcome = 'dies' if unit.dead else 'becomes Stable' if unit.stable else f'{unit.death_successes} successes, {unit.death_failures} failures'
    return f'death save {face}' + (f' + {extra}' if extra else '') + f': {outcome}'
