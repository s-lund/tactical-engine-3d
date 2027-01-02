"""Metamagic Options, Sorcerer, rules/SRD_CC_v5.2.pdf; see NOTICE.

Readiness changes no resources. Effective definitions drive both previews and
resolution; the original slot is retained separately for Twinned Spell.
"""
from dataclasses import replace
from models import DecisionOption, HealingAllocation
from srd.dice import Dice, ability_modifier

COSTS = {'careful': 1, 'distant': 1, 'empowered': 1, 'extended': 1,
         'heightened': 2, 'quickened': 2, 'seeking': 1, 'subtle': 1, 'transmuted': 1, 'twinned': 1}
ELEMENTS = ('acid', 'cold', 'fire', 'lightning', 'poison', 'thunder')
TWINNABLE = {'command', 'charm_person', 'animal_friendship', 'hold_person', 'invisibility', 'blindness_deafness', 'enhance_ability', 'fly', 'bane', 'hideous_laughter', 'longstrider', 'jump', 'spider_climb'}


def known(unit, key):
    return unit.class_kit == 'sorcerer' and unit.class_level >= 2 and key in unit.metamagic_choices


def sorcerer_spell(unit, spell=None):
    if unit.class_kit != 'sorcerer':
        return False
    if spell is None:
        return True
    from srd.spell_access import SPELLS, SUBCLASS_SPELLS
    if unit.class_level >= 3 and spell in SUBCLASS_SPELLS.get('sorcerer', []):
        return True
    from srd.magic_initiate import _in_class_selection, grant_for_spell
    if grant_for_spell(unit, spell) is not None and not _in_class_selection(unit, spell):
        return False
    return 'sorcerer' in SPELLS.get(spell, {}).get('classes', [])


def source_activation(unit, ability):
    return unit is not None and (
        ability.id == 'spiritual_weapon' and unit.concentrating_ability == 'spiritual_weapon'
        or ability.id == 'flame_blade_attack' and 'flame_blade' in unit.conditions
        or ability.id in {'move_flaming_sphere', 'redirect_gust_of_wind', 'move_moonbeam', 'expeditious_dash', 'heat_metal_burn', 'jump_leap', 'levitate_altitude'}
        or ability.id == 'hunters_mark' and unit.concentrating_ability == 'hunters_mark'
        and not unit.concentration_target_ids)


def effective(unit, ability):
    # Quickened/Distant modify a casting, not a later source-owned activation.
    if source_activation(unit, ability):
        return ability
    if unit is None or ability.kind not in {'spell', 'cantrip'} or ability.metamagic:
        return ability
    key = unit.metamagic_readied
    if not key:
        return ability
    changes = dict(metamagic=key, paid_slot_level=ability.slot_level)
    if key == 'distant':
        changes.update(range_feet=30 if ability.touch else ability.range_feet * 2,
                       touch=False)
    elif key == 'extended':
        changes['duration_rounds'] = min(14400, ability.duration_rounds * 2)
    elif key == 'twinned':
        from srd.abilities import ABILITIES
        changes.update(slot_level=ability.slot_level + 1,
                       max_targets=ability.slot_level + 2 - ABILITIES[ability.id].slot_level,
                       multi_confirm=True)
    elif key == 'quickened':
        changes['cost'] = 'bonus'
    return replace(ability, **changes)


def effective_metamagic_cost(unit, key: str) -> int:
    """Sorcerer Level 20: Arcane Apotheosis (p. 66) — 1 Metamagic/turn costs 0 SP while Innate Sorcery active."""
    base = COSTS[key]
    from srd.c5_tier4 import arcane_apotheosis_free_available
    if arcane_apotheosis_free_available(unit):
        return 0
    return base


def _spend_metamagic_sp(unit, key: str) -> None:
    from srd.c5_tier4 import arcane_apotheosis_free_available
    if arcane_apotheosis_free_available(unit):
        unit.feature_uses['arcane_apotheosis_used'] = 1
        return
    unit.feature_uses['sorcery_points'] -= COSTS[key]


def reason(unit, ability):
    key = ability.metamagic
    if not key:
        return None
    from srd.abilities import ABILITIES
    base = ABILITIES[ability.id]
    if not known(unit, key):
        return 'Select this Metamagic option at advancement first.'
    need = effective_metamagic_cost(unit, key)
    if unit.feature_uses.get('sorcery_points', 0) < need:
        return f'Need {need} Sorcery Points.'
    if key in {'careful', 'heightened'} and not base.save_ability:
        return 'This spell does not force a saving throw.'
    if key == 'distant' and not base.touch and (base.range_feet < 5 or base.target_filter == 'self' or base.id in {'fear', 'burning_hands', 'thunderwave', 'misty_step'}):
        return 'Distant Spell requires Touch or a range of at least 5 feet, not Self.'
    if key == 'extended' and base.duration_rounds < 10:
        return 'Extended Spell requires a duration of at least one minute.'
    if key == 'quickened' and (base.cost != 'action' or unit.leveled_spell_this_turn):
        return 'Quickened Spell requires an Action spell and no earlier level 1+ spell this turn.'
    if key == 'twinned' and base.id not in TWINNABLE:
        return 'Twinned Spell requires upcasting that adds a creature.'
    if key == 'transmuted' and base.id not in {'fireball', 'fire_bolt', 'sorcerous_burst', 'burning_hands', 'thunderwave', 'shatter', 'chromatic_orb', 'dragons_breath', 'scorching_ray', 'acid_arrow', 'acid_splash', 'poison_spray', 'ray_of_frost', 'ray_of_sickness', 'flame_blade', 'flaming_sphere', 'ice_knife', 'heat_metal'}:
        return 'This spell has no supported elemental damage to transmute.'
    return None


def begin(game, caster, ability, *, force=False, targets=None, damage_type=None):
    if ability.kind not in {'spell', 'cantrip'} or source_activation(caster, ability):
        return
    from tactical_checks import _checks
    context = _checks.get()
    signature = (caster.id, ability.id)
    if context is not None and not force and context.get('prepared_spell') == signature:
        return
    key = ability.metamagic
    failure = reason(caster, ability)
    if failure:
        raise ValueError(failure)
    data = {'spell': ability.id, 'modifier': key, 'duration': ability.duration_rounds}
    from feature_choices import choose
    if key in {'careful', 'heightened'}:
        cap = max(1, ability_modifier(caster.charisma)) if key == 'careful' else 1
        recipients = [u for u in (targets if targets is not None else game.units.values())
                      if u.controller != 'scenery' and not u.dead]
        selected, allocations = choose(caster, 'metamagic_targets', key.title() + ' Spell',
            f'Choose up to {cap} affected creatures. Only their saves against this spell change.',
            [DecisionOption(id='use', label='Confirm')],
            allocations=[HealingAllocation(unit_id=u.id, name=u.name, maximum=1, recommended=0) for u in recipients], pool=cap)
        data['targets'] = [key for key, amount in allocations.items() if amount] if selected != 'skip' else []
        if not data['targets']:
            data['modifier'] = key = ''
    if key == 'transmuted':
        original = ('cold' if ability.id == 'ice_knife' else damage_type) or {'fireball': 'fire', 'fire_bolt': 'fire', 'sorcerous_burst': 'fire',
            'burning_hands': 'fire', 'thunderwave': 'thunder', 'shatter': 'thunder',
            'scorching_ray': 'fire', 'acid_arrow': 'acid', 'acid_splash': 'acid',
            'poison_spray': 'poison', 'ray_of_frost': 'cold', 'ray_of_sickness': 'poison',
            'flame_blade': 'fire', 'flaming_sphere': 'fire', 'ice_knife': 'cold', 'heat_metal': 'fire'}.get(ability.id)
        if original not in ELEMENTS:
            # Transmuted Spell, SRD_CC_v5.2.pdf: an actual selected Psychic
            # Burst cannot spend points for an inapplicable elemental change.
            raise ValueError('Transmuted Spell requires elemental damage.')
        selected, _ = choose(caster, 'transmuted_spell', 'Transmuted Spell', 'Choose the elemental damage type.',
            [DecisionOption(id=element, label=element.title()) for element in ELEMENTS if element != original])
        if selected == 'skip':
            data['modifier'] = key = ''
        else:
            data['damage_type'] = selected
    if key:
        _spend_metamagic_sp(caster, key)
    caster.metamagic_cast = data
    caster.spell_modifiers[ability.id] = dict(data)
    if context is not None:
        context['spell_source'] = caster.id
        context['prepared_spell'] = signature
    caster.metamagic_readied = ''
    if key == 'quickened' and 'quickened_used' not in caster.conditions:
        caster.conditions.append('quickened_used')


def empower(caster, faces, die, dice):
    if not faces or not known(caster, 'empowered') or caster.feature_uses.get('sorcery_points', 0) < effective_metamagic_cost(caster, 'empowered'):
        return faces
    from feature_choices import choose
    cap = min(len(faces), max(1, ability_modifier(caster.charisma)))
    cost = effective_metamagic_cost(caster, 'empowered')
    cost_label = '0 SP (Arcane Apotheosis)' if cost == 0 else '1 Sorcery Point'
    option, allocated = choose(caster, 'metamagic_empowered', 'Empowered Spell',
        f'Damage dice: {faces}. Spend {cost_label} to reroll up to {cap}; keep the new rolls.',
        [DecisionOption(id='use', label='Reroll selected dice')],
        allocations=[HealingAllocation(unit_id=str(i), name=f'Die {i+1}: {face} (d{die})', maximum=1, recommended=0)
                     for i, face in enumerate(faces)], pool=cap)
    indices = [int(key) for key, value in allocated.items() if value]
    if option == 'skip' or not indices:
        return faces
    _spend_metamagic_sp(caster, 'empowered')
    result = list(faces)
    for i in indices:
        result[i] = dice.roll(1, die)
    return result


def seeking(caster, result, dice, *, damage_dice, damage_die, damage_modifier, auto_crit=False):
    if result.outcome != 'miss' or not known(caster, 'seeking') or caster.feature_uses.get('sorcery_points', 0) < effective_metamagic_cost(caster, 'seeking'):
        return result
    from feature_choices import use
    cost = effective_metamagic_cost(caster, 'seeking')
    cost_label = '0 SP (Arcane Apotheosis)' if cost == 0 else '1 Sorcery Point'
    if not use(caster, 'metamagic_seeking', 'Seeking Spell',
               f'Spell attack d20 {result.d20}, total {result.d20_total} missed AC {result.target_ac}. Spend {cost_label} to reroll the d20 and keep it?'):
        return result
    _spend_metamagic_sp(caster, 'seeking')
    face = dice.d20()
    total = result.d20_total - result.d20 + face
    hit = face == 20 or face != 1 and total >= result.target_ac
    critical = hit and (face == 20 or auto_crit)
    faces = tuple(dice.roll_faces(damage_dice * (2 if critical else 1), damage_die)) if hit else ()
    return replace(result, d20=face, d20_total=total, outcome='hit' if hit else 'miss',
        critical=critical, damage_faces=faces, damage=max(0, sum(faces)+damage_modifier) if hit else 0)


def save_context(target, source):
    from tactical_checks import _checks, _game
    context = _checks.get()
    data = {}
    if context and context.get('spell_source'):
        game = _game(context['host'])
        caster = game.units.get(context['spell_source'])
        if caster and (source is None or caster.id == source.id):
            data = caster.metamagic_cast
    return data if target is not None and target.id in data.get('targets', []) else {}
