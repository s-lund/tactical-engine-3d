"""Rogue / Thief and Life Domain, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from srd.feature_rules import is_subclass


RARE_LANGUAGES = ('abyssal', 'celestial', 'deep_speech', 'druidic', 'infernal',
                  'primordial', 'sylvan', 'thieves_cant', 'undercommon')


def thief(unit):
    return is_subclass(unit, 'rogue', 'thief')


def preserve_recipients(caster, units):
    from srd.grapple import distance
    from los import cover_between
    from srd.spells_l4_l6.magic_jar import soul_only
    return [u for u in units if u.controller != 'scenery' and not u.dead and not soul_only(u)
            and 'healing_blocked' not in u.conditions and u.hp < u.hp_max // 2
            and distance(caster, u) <= 6 and cover_between(caster, u, units) != 'total']


def jump_distance(unit, *, high=False, running=True):
    """Second-Story Work / High Jump / Long Jump; feet, authored routes only."""
    from srd.dice import ability_modifier
    score = max(unit.strength, unit.dexterity) if thief(unit) else unit.strength
    distance = max(0, 3 + ability_modifier(score)) if high else score
    return distance if running else distance / 2


def reset_aim(unit):
    unit.moved_this_turn = False
    unit.steady_aim = False
    unit.aim_speed_locked = False
