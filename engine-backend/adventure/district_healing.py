"""BM18 exploration healing for district campaigns. SRD-derived: see NOTICE.

Spells → Healing Word, Cure Wounds; Equipment → Potion of Healing; Life Domain →
Disciple of Life; Playing the Game → Damage and Healing; Spellcasting → Using a
Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf.
Engine adaptations approved by the user (30 September 2026): each heal takes one
round of exploration time; any conscious hero may use a potion from any party
stash; Healing Word needs a lit room, a lit party light or the caster's Darkvision.
A call that omits ``slot_level`` keeps the BM18 behaviour (a free Magic Initiate
use first, otherwise one 1st-level slot). An explicit ``slot_level`` is a paid cast
(Using a Higher-Level Spell Slot): it spends only that slot even when a free use
is available, and Cure Wounds / Healing Word heal an extra 2d8 / 2d4 for each slot
level above 1. Disciple of Life adds 2 plus that paid slot level.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from adventure import district_services as services
from adventure.district_state import State
from combat_log import format_heal_line
from consumables import POTION
from models import Unit
from srd.abilities import (FULL_HP_REASON, NO_SLOTS_REASON, SLOT_MISSING_REASONS, WILD_SHAPE_FORM_REASON,
                           get_ability, granted_ability_ids_for, spellcasting_modifier)
from srd.dice import Dice
from srd.dying import recover_consciousness

HEAL_ROUNDS = 1  # Casting Time: Action / Bonus Action; one 6-second round.
# ability id -> (dice count, die, adds the spellcasting modifier, flat bonus)
HEALS = {
    'healing_word': (2, 4, True, 0),
    'cure_wounds': (2, 8, True, 0),
    'potion_healing': (2, 4, False, 2),
    'potion_greater_healing': (4, 4, False, 4),
    'potion_superior_healing': (8, 4, False, 8),
    'potion_supreme_healing': (10, 4, False, 20),
}
POTION_ITEM_IDS = {
    'potion_healing': POTION,
    'potion_greater_healing': 'potion_greater_healing',
    'potion_superior_healing': 'potion_superior_healing',
    'potion_supreme_healing': 'potion_supreme_healing',
}
SPELLS = ('healing_word', 'cure_wounds')


@dataclass(frozen=True)
class Outcome:
    healed: int
    line: str


def _unit(state: State, hero_id: str) -> Unit:
    unit = state.party.units.get(hero_id) if isinstance(hero_id, str) else None
    if unit is None:
        raise ValueError('Choose a hero in this party.')
    return unit


def potion_owner(state: State, healer_id: str, target_id: str, potion_ability: str = 'potion_healing') -> str | None:
    """Healer's own stash/carried first, then the target's, then party order."""
    item_id = POTION_ITEM_IDS.get(potion_ability, POTION)
    order = [healer_id, target_id, *state.party.records]
    for key in dict.fromkeys(order):
        rec = state.party.records.get(key)
        if rec is None:
            continue
        if any(item.id == item_id for item in rec.stash):
            return key
        if any(s.id == item_id and s.qty > 0 and s.identified for s in rec.carried):
            return key
    return None


def can_see(state: State, lighting: str, caster: Unit) -> bool:
    if 'blinded' in caster.conditions:
        return False
    return lighting != 'dark' or services.has_light(state, 1) or caster.darkvision_feet > 0


def reason(state: State, lighting: str, healer_id: str, ability_id: str, target_id: str,
           slot_level: int | None = None) -> str | None:
    """English refusal, or None when this heal is legal now. Checked before any spend.

    ``slot_level`` is an explicit paid slot rank (spells only); None keeps the legacy path.
    """
    if state.mode != 'explore':
        return 'Healing here is only available while exploring.'
    if ability_id not in HEALS:
        return 'That is not an exploration heal.'
    healer, target = _unit(state, healer_id), _unit(state, target_id)
    if not services.eligible(state, healer_id):
        return f'{healer.name} cannot act.'
    if target.dead:
        return f'{target.name} is dead.'
    if target.hp >= target.hp_max:
        return FULL_HP_REASON
    if 'healing_blocked' in target.conditions:
        return 'Chill Touch prevents regaining Hit Points.'
    if ability_id in POTION_ITEM_IDS:
        if slot_level is not None:
            return f'A {get_ability(ability_id).label} is not cast with a spell slot.'
        return None if potion_owner(state, healer_id, target_id, ability_id) else f'The party has no {get_ability(ability_id).label}.'
    if slot_level is not None and (type(slot_level) is not int or slot_level not in (1, 2, 3, 4, 5, 6, 7, 8, 9)):
        return 'Choose a represented spell slot level from 1 to 9.'
    if ability_id not in granted_ability_ids_for(healer):
        return f'{healer.name} does not have {get_ability(ability_id).label} ready.'
    from srd.barbarian import raging
    if raging(healer):
        return 'You cannot cast spells while Raging.'
    if (healer.wild_shape_backup or 'wild_shape' in healer.conditions) and not (healer.class_kit == 'druid' and healer.class_level >= 18):
        return WILD_SHAPE_FORM_REASON
    from srd.magic_initiate import free_cast_available, free_use_key_for_spell
    if slot_level is not None:
        if getattr(healer, f'spell_slots_{slot_level}', 0) <= 0:
            return SLOT_MISSING_REASONS.get(slot_level, NO_SLOTS_REASON)
    elif healer.spell_slots_1 <= 0 and not free_cast_available(healer, ability_id):
        if free_use_key_for_spell(healer, ability_id) is not None and healer.spell_slots_1_max == 0:
            return 'Free Magic Initiate cast used (recharges on Long Rest).'
        return NO_SLOTS_REASON
    if ability_id == 'healing_word' and not can_see(state, lighting, healer):
        return f'{healer.name} cannot see well enough here to cast Healing Word.'
    return None


def heal(state: State, lighting: str, healer_id: str, ability_id: str, target_id: str,
         rng: random.Random, *, program=None, work=None, slot_level: int | None = None) -> Outcome:
    failure = reason(state, lighting, healer_id, ability_id, target_id, slot_level)
    if failure:
        raise ValueError(failure)
    healer, target = state.party.units[healer_id], state.party.units[target_id]
    ability = get_ability(ability_id)
    count, die, add_mod, flat = HEALS[ability_id]
    from srd.magic_initiate import free_cast_available, free_use_key_for_spell
    used_free = False
    paid_rank: int | None = None
    if ability_id in POTION_ITEM_IDS:
        item_id = POTION_ITEM_IDS[ability_id]
        record = state.party.records[potion_owner(state, healer_id, target_id, ability_id)]
        stash_idx = next((i for i, item in enumerate(record.stash) if item.id == item_id), None)
        if stash_idx is not None:
            record.stash.pop(stash_idx)
        else:
            for stack in record.carried:
                if stack.id == item_id and stack.qty > 0 and stack.identified:
                    stack.qty -= 1
                    break
            record.carried = [s for s in record.carried if s.qty > 0]
    elif slot_level is None and free_cast_available(healer, ability_id):
        key = free_use_key_for_spell(healer, ability_id)
        assert key is not None
        healer.feature_uses[key] -= 1
        used_free = True
    else:
        # Explicit rank spends exactly that slot; the omitted legacy path spends a 1st-level slot.
        paid_rank = 1 if slot_level is None else slot_level
        from srd.epic_boons import spend_cast_spell_slot
        spend_cast_spell_slot(healer, paid_rank, rng)
        if ability_id in SPELLS:  # Using a Higher-Level Spell Slot: +1 die set per level above 1.
            count *= paid_rank
    from srd.c5_tier4 import has_supreme_healing
    if ability_id in SPELLS and has_supreme_healing(healer):
        faces = [die] * count
    else:
        faces = Dice(rng).roll_faces(count, die)
    from srd.feature_rules import disciple_healing
    disciple_bonus = disciple_healing(healer, ability, paid_rank=paid_rank) if paid_rank else 0
    modifier = (spellcasting_modifier(healer, ability_id) if add_mod else flat) + disciple_bonus
    healed = min(max(0, sum(faces) + modifier), target.hp_max - max(target.hp, 0))
    was_down = target.hp <= 0
    target.hp = max(0, target.hp) + healed
    if was_down and target.hp > 0:
        # Dropping to 0 Hit Points: regaining any Hit Points ends dying/Unconscious.
        recover_consciousness(target)
    _, amount = format_heal_line(healer, target, ability_name=ability.label, die=die,
                                 faces=faces, modifier=modifier, total=healed)
    amount = amount.removeprefix(f'{ability.label} ')  # The opening already names it.
    if ability_id not in POTION_ITEM_IDS:
        opening = f'{healer.name} casts {ability.label} on {target.name}'
        if paid_rank and paid_rank > 1:
            opening += f' using a level {paid_rank} slot'
    elif healer_id == target_id:
        opening = f'{healer.name} drinks a {ability.label}'
    else:
        opening = f'{healer.name} gives {target.name} a {ability.label}'
    woke = f' {target.name} regains consciousness.' if was_down and target.hp > 0 else ''
    line = f'{opening}: {amount} ({target.hp}/{target.hp_max} HP).{woke}'
    # The heal applies at once; its round then passes (death saves, light, effects).
    # Any later HP loss in that round is reported separately by the player notes.
    services.elapse(state, HEAL_ROUNDS, rng, program=program, work=work)
    return Outcome(healed, line)


def options(state: State, lighting: str) -> list[tuple[str, str, str, str | None]]:
    """(healer, ability, target, reason) rows for the player projection.

    Only injured, living targets appear. Each healer lists a spell only when it
    is ready; potion rows appear while any party stash holds one.
    """
    if state.mode != 'explore':
        return []
    injured = [key for key, unit in state.party.units.items() if not unit.dead and unit.hp < unit.hp_max]
    rows = []
    has_potion_ids = [
        pid for pid in POTION_ITEM_IDS
        if potion_owner(state, next(iter(state.party.records), ''), next(iter(state.party.records), ''), pid) is not None
    ]
    for target in injured:
        for healer, unit in state.party.units.items():
            if not services.eligible(state, healer):
                continue  # A downed or incapacitated hero is healed, never a healer.
            for ability in SPELLS:
                if ability in granted_ability_ids_for(unit):  # Legacy rows; paid ranks are TKT-62.
                    rows.append((healer, ability, target, reason(state, lighting, healer, ability, target)))
            for pid in has_potion_ids:
                rows.append((healer, pid, target,
                             reason(state, lighting, healer, pid, target)))
    return rows


def rank_options(state: State, lighting: str) -> list[tuple[str, str, str, int | None, str | None]]:
    """(healer, ability, target, slot_level, reason) rows including paid higher-level slots.

    Spellcasting → Using a Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf p. 104.
    Free Magic Initiate casts stay distinct (slot_level=None) from explicit paid ranks (1..6).
    When no free cast or spell slot of any rank remains, one refused row (slot_level=None) is kept.
    """
    if state.mode != 'explore':
        return []
    from srd.magic_initiate import free_cast_available
    injured = [key for key, unit in state.party.units.items() if not unit.dead and unit.hp < unit.hp_max]
    rows: list[tuple[str, str, str, int | None, str | None]] = []
    has_potion_ids = [
        pid for pid in POTION_ITEM_IDS
        if potion_owner(state, next(iter(state.party.records), ''), next(iter(state.party.records), ''), pid) is not None
    ]
    for target in injured:
        for healer, unit in state.party.units.items():
            if not services.eligible(state, healer):
                continue
            for ability in SPELLS:
                if ability not in granted_ability_ids_for(unit):
                    continue
                has_free = free_cast_available(unit, ability)
                paid_ranks = [r for r in (1, 2, 3, 4, 5, 6, 7, 8, 9) if getattr(unit, f'spell_slots_{r}', 0) > 0]
                if has_free:
                    rows.append((healer, ability, target, None,
                                 reason(state, lighting, healer, ability, target, slot_level=None)))
                for rank in paid_ranks:
                    rows.append((healer, ability, target, rank,
                                 reason(state, lighting, healer, ability, target, slot_level=rank)))
                if not has_free and not paid_ranks:
                    rows.append((healer, ability, target, None,
                                 reason(state, lighting, healer, ability, target, slot_level=None)))
            for pid in has_potion_ids:
                rows.append((healer, pid, target, None,
                             reason(state, lighting, healer, pid, target, slot_level=None)))
    return rows
