"""Session XP and SRD Character Advancement (rules/SRD_CC_v5.2.pdf)."""

from __future__ import annotations

from models import Unit
from srd.classes import kit_of_kind
from srd.dice import ability_modifier
from srd.l2_catalog import CLASS_L2_FEATURES, CLASS_L2_SPELLS, second_level_slots

# Character Advancement, rules/SRD_CC_v5.2.pdf p23. Per-character XP (Levels 1–20).
XP_TO_LEVEL = {
    2: 300,
    3: 900,
    4: 2700,
    5: 6500,
    6: 14000,
    7: 23000,
    8: 34000,
    9: 48000,
    10: 64000,
    11: 85000,
    12: 100000,
    13: 120000,
    14: 140000,
    15: 165000,
    16: 195000,
    17: 225000,
    18: 265000,
    19: 305000,
    20: 355000,
}

MAX_ADVANCEMENT_LEVEL = 20

# All twelve SRD 5.2 supported L5–L12 class/subclass builds; eligibility follows build, never art.
LEVEL_FIVE_SUBCLASSES = {
    'fighter': 'champion',
    'sorcerer': 'draconic_sorcery',
    'cleric': 'life_domain',
    'rogue': 'thief',
    'wizard': 'evoker',
    'barbarian': 'berserker',
    'bard': 'college_of_lore',
    'paladin': 'devotion',
    'ranger': 'hunter',
    'druid': 'circle_of_the_land',
    'monk': 'warrior_of_the_open_hand',
    'warlock': 'fiend_patron',
}
SUPPORTED_SUBCLASSES = LEVEL_FIVE_SUBCLASSES


def advancement_cap(unit: Unit) -> int:
    kit = kit_of_kind(unit.kind, unit.class_kit)
    return MAX_ADVANCEMENT_LEVEL if LEVEL_FIVE_SUBCLASSES.get(kit) == unit.subclass else 4


def proficiency_bonus_for_level(level: int) -> int:
    """Character Advancement table, rules/SRD_CC_v5.2.pdf p23 (+2 L1–4, +3 L5–8, +4 L9–12)."""
    if level >= 17:
        return 6
    if level >= 13:
        return 5
    if level >= 9:
        return 4
    if level >= 5:
        return 3
    return 2


HIT_DIE = {
    "barbarian": 12,
    "fighter": 10,
    "wizard": 6,
    "cleric": 8,
    "rogue": 8,
    "mage": 6,
    "elf_rogue": 8,
    "bard": 8,
    "sorcerer": 6,
    "paladin": 10,
    "druid": 8,
    "ranger": 10,
    "monk": 8,
    "warlock": 8,
}

# Part 3 event ids → party XP. Combat uses encounter.xp_base separately.
EVENT_XP = {
    "quest_accepted": 100,
    "rumour.kellow": 100,
    "rumour.ilve": 100,
    "rumour.gorney": 100,
    "clue.tailings": 200,
    "clue.gorney_sighting": 150,
    "clue.journal": 200,
    "clue.name": 200,
    "gate.mine_located": 300,
    "prisoner_freed": 150,
    "prisoner_returned": 100,
    "dig_stopped": 500,
}


def xp_each(party_xp: int, party_size: int) -> int:
    if party_size <= 0:
        return 0
    return party_xp // party_size


def level_for_xp(party_xp: int, party_size: int) -> int:
    each = xp_each(party_xp, party_size)
    for level in range(MAX_ADVANCEMENT_LEVEL, 1, -1):
        if each >= XP_TO_LEVEL[level]:
            return level
    return 1


def hit_die_for(kind: str, class_kit: str = "") -> int:
    kit = class_kit or kit_of_kind(kind)
    return HIT_DIE.get(kit, HIT_DIE.get(kind, 8))


def hp_gain_for_level(constitution: int, kind: str, class_kit: str = "") -> int:
    """Deterministic average: floor(die/2)+1 + CON mod, minimum 1."""
    die = hit_die_for(kind, class_kit)
    gained = (die // 2 + 1) + ability_modifier(constitution)
    return max(1, gained)


# Spell Slots per Spell Level (ranks 1–9), Classes Features tables, rules/SRD_CC_v5.2.pdf.
_FULL_CASTER_SLOTS: dict[int, tuple[int, int, int, int, int, int, int, int, int]] = {
    1:  (2, 0, 0, 0, 0, 0, 0, 0, 0),
    2:  (3, 0, 0, 0, 0, 0, 0, 0, 0),
    3:  (4, 2, 0, 0, 0, 0, 0, 0, 0),
    4:  (4, 3, 0, 0, 0, 0, 0, 0, 0),
    5:  (4, 3, 2, 0, 0, 0, 0, 0, 0),
    6:  (4, 3, 3, 0, 0, 0, 0, 0, 0),
    7:  (4, 3, 3, 1, 0, 0, 0, 0, 0),
    8:  (4, 3, 3, 2, 0, 0, 0, 0, 0),
    9:  (4, 3, 3, 3, 1, 0, 0, 0, 0),
    10: (4, 3, 3, 3, 2, 0, 0, 0, 0),
    11: (4, 3, 3, 3, 2, 1, 0, 0, 0),
    12: (4, 3, 3, 3, 2, 1, 0, 0, 0),
    13: (4, 3, 3, 3, 2, 1, 1, 0, 0),
    14: (4, 3, 3, 3, 2, 1, 1, 0, 0),
    15: (4, 3, 3, 3, 2, 1, 1, 1, 0),
    16: (4, 3, 3, 3, 2, 1, 1, 1, 0),
    17: (4, 3, 3, 3, 2, 1, 1, 1, 1),
    18: (4, 3, 3, 3, 3, 1, 1, 1, 1),
    19: (4, 3, 3, 3, 3, 2, 1, 1, 1),
    20: (4, 3, 3, 3, 3, 2, 2, 1, 1),
}
_HALF_CASTER_SLOTS: dict[int, tuple[int, int, int, int, int, int, int, int, int]] = {
    1:  (2, 0, 0, 0, 0, 0, 0, 0, 0),
    2:  (2, 0, 0, 0, 0, 0, 0, 0, 0),
    3:  (3, 0, 0, 0, 0, 0, 0, 0, 0),
    4:  (3, 0, 0, 0, 0, 0, 0, 0, 0),
    5:  (4, 2, 0, 0, 0, 0, 0, 0, 0),
    6:  (4, 2, 0, 0, 0, 0, 0, 0, 0),
    7:  (4, 3, 0, 0, 0, 0, 0, 0, 0),
    8:  (4, 3, 0, 0, 0, 0, 0, 0, 0),
    9:  (4, 3, 2, 0, 0, 0, 0, 0, 0),
    10: (4, 3, 2, 0, 0, 0, 0, 0, 0),
    11: (4, 3, 3, 0, 0, 0, 0, 0, 0),
    12: (4, 3, 3, 0, 0, 0, 0, 0, 0),
    13: (4, 3, 3, 1, 0, 0, 0, 0, 0),
    14: (4, 3, 3, 1, 0, 0, 0, 0, 0),
    15: (4, 3, 3, 2, 0, 0, 0, 0, 0),
    16: (4, 3, 3, 2, 0, 0, 0, 0, 0),
    17: (4, 3, 3, 3, 1, 0, 0, 0, 0),
    18: (4, 3, 3, 3, 1, 0, 0, 0, 0),
    19: (4, 3, 3, 3, 2, 0, 0, 0, 0),
    20: (4, 3, 3, 3, 2, 0, 0, 0, 0),
}
_FULL_CASTERS = frozenset({'wizard', 'cleric', 'bard', 'sorcerer', 'druid'})
_HALF_CASTERS = frozenset({'paladin', 'ranger'})


def spell_slots_for_level(level: int, kit: str) -> tuple[int, int, int, int, int, int, int, int, int]:
    """Return (L1..L9) spell slot counts for a class at `level`."""
    clamped = max(1, min(MAX_ADVANCEMENT_LEVEL, level))
    if kit == 'warlock':
        from srd.c5_warlock import pact_slot_profile
        count, rank = pact_slot_profile(clamped)
        slots = [0, 0, 0, 0, 0, 0, 0, 0, 0]
        slots[rank - 1] = count
        return tuple(slots)  # type: ignore[return-value]
    if kit in _FULL_CASTERS:
        return _FULL_CASTER_SLOTS[clamped]
    if kit in _HALF_CASTERS:
        return _HALF_CASTER_SLOTS[clamped]
    return (0, 0, 0, 0, 0, 0, 0, 0, 0)


def first_level_slots(level: int, kit: str = "") -> int:
    """Spell slots column 1 from class Features tables, rules/SRD_CC_v5.2.pdf."""
    if kit in {"paladin", "ranger"}:
        if level >= 5:
            return 4
        if level >= 3:
            return 3
        return 2
    if level >= 3:
        return 4
    if level >= 2:
        return 3
    return 2


def _grant(unit, ability_id: str) -> None:
    if ability_id not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, ability_id]


def apply_class_level(unit, level: int):
    """Raise a L1 sheeted hero to `level`. Character Advancement, SRD 5.2.

    Does not stub subclass features.
    """
    from srd.kits import apply_fighting_style_bonuses

    if level > advancement_cap(unit):
        raise ValueError('Level 5+ currently supports the twelve accepted SRD subclasses.')
    if level <= 1:
        return unit
    kit = kit_of_kind(unit.kind, unit.class_kit)
    current = max(1, unit.class_level)
    from srd.c5_species import unit_species_id
    is_dwarf = unit_species_id(unit) == 'dwarf'
    for next_level in range(current + 1, level + 1):
        unit.class_level = next_level
        gained = hp_gain_for_level(unit.constitution, unit.kind, unit.class_kit) + int(is_dwarf)
        unit.hp_max += gained
        if unit.hp > 0 and not unit.dead:
            unit.hp += gained
        if kit == 'barbarian':
            from srd.barbarian import rage_capacity
            unit.feature_uses['rage'] = rage_capacity(next_level)
            if next_level >= 3:
                unit.subclass = 'berserker'
        if kit == 'monk':
            from srd.c5_monk import monk_feature_capacity, monk_granted_abilities
            if next_level >= 3:
                unit.subclass = 'warrior_of_the_open_hand'
            for key, cap in monk_feature_capacity(unit).items():
                unit.feature_uses[key] = cap
            for aid in monk_granted_abilities(next_level, unit.subclass):
                _grant(unit, aid)
        if kit == 'warlock':
            unit.spellcasting_ability = 'charisma'
            if next_level >= 3:
                unit.subclass = 'fiend_patron'
            from srd.c5_warlock import warlock_feature_capacity, warlock_granted_abilities
            for key, cap in warlock_feature_capacity(unit).items():
                unit.feature_uses[key] = cap
            for aid in warlock_granted_abilities(unit):
                _grant(unit, aid)
        slot_counts = spell_slots_for_level(next_level, kit)
        for rank, count in enumerate(slot_counts, 1):
            setattr(unit, f'spell_slots_{rank}_max', count)
            setattr(unit, f'spell_slots_{rank}', count)
        if kit == 'bard':
            unit.feature_uses.setdefault('bardic', max(1, ability_modifier(unit.charisma)))
            _grant(unit, 'bardic_inspiration')
        if next_level >= 5:
            if kit == 'bard':
                _grant(unit, 'font_of_inspiration')
            if kit == 'druid':
                _grant(unit, 'wild_resurgence_shape')
                _grant(unit, 'wild_resurgence_slot')
            if kit == 'paladin':
                unit.feature_uses['find_steed_free'] = 1
                _grant(unit, 'find_steed')
            if kit == 'ranger':
                unit.feature_uses['hunters_mark_free'] = (
                    6 if next_level >= 17 else (5 if next_level >= 13 else (4 if next_level >= 9 else 3))
                )
        if next_level >= 6:
            if kit == 'cleric':
                unit.feature_uses['channel_divinity'] = 4 if next_level >= 18 else 3
            if kit == 'druid':
                unit.feature_uses['wild_shape'] = 4 if next_level >= 17 else 3
                unit.feature_uses['natural_recovery_free'] = 1
        if next_level >= 9:
            if kit == 'fighter':
                unit.feature_uses['indomitable'] = 3 if next_level >= 17 else (2 if next_level >= 13 else 1)
        if next_level >= 10:
            if kit == 'fighter':
                unit.feature_uses['second_wind'] = 4
            if kit == 'cleric':
                unit.feature_uses['divine_intervention'] = 1
            if kit == 'ranger':
                unit.feature_uses['tireless'] = max(1, ability_modifier(unit.wisdom))
        if next_level >= 11:
            if kit == 'paladin':
                unit.feature_uses['channel_divinity'] = 3
        if next_level >= 14:
            if kit == 'barbarian' and unit.subclass == 'berserker':
                unit.feature_uses['intimidating_presence'] = 1
                _grant(unit, 'intimidating_presence')
            if kit == 'druid' and unit.subclass == 'circle_of_the_land':
                _grant(unit, 'natures_sanctuary')
                _grant(unit, 'move_natures_sanctuary')
            if kit == 'ranger':
                unit.feature_uses['natures_veil'] = max(1, ability_modifier(unit.wisdom))
                _grant(unit, 'natures_veil')
            if kit == 'sorcerer' and unit.subclass == 'draconic_sorcery':
                unit.feature_uses['dragon_wings'] = 1
                _grant(unit, 'dragon_wings')
                _grant(unit, 'end_dragon_wings')
            if kit == 'wizard' and unit.subclass == 'evoker':
                _grant(unit, 'overchannel')
        if next_level >= 15:
            if kit == 'barbarian':
                unit.feature_uses['persistent_rage_recover'] = 1
        if next_level >= 17:
            if kit == 'fighter':
                unit.feature_uses['action_surge'] = 2
            if kit == 'monk' and unit.subclass == 'warrior_of_the_open_hand':
                _grant(unit, 'quivering_palm_end')
        if next_level >= 18:
            if kit == 'monk':
                _grant(unit, 'superior_defense')
            if kit == 'ranger' and 'blindsight_30' not in unit.senses:
                unit.senses = [*unit.senses, 'blindsight_30']
            if kit == 'sorcerer' and unit.subclass == 'draconic_sorcery':
                unit.feature_uses['dragon_companion_free'] = 1
        if next_level >= 20:
            if kit == 'barbarian':
                # Barbarian Level 20: Primal Champion (SRD 5.2 p. 30): STR & CON +4 (max 25).
                if not unit.feature_uses.get('primal_champion_applied'):
                    from srd.advancement_stats import apply_increases
                    str_inc = min(4, max(0, 25 - unit.strength))
                    con_inc = min(4, max(0, 25 - unit.constitution))
                    incs = {k: v for k, v in (('strength', str_inc), ('constitution', con_inc)) if v > 0}
                    if incs:
                        apply_increases(unit, incs, cap=25)
                    unit.feature_uses['primal_champion_applied'] = 1
            if kit == 'monk':
                # Monk Level 20: Body and Mind (SRD 5.2 p. 52): DEX & WIS +4 (max 25).
                if not unit.feature_uses.get('body_and_mind_applied'):
                    from srd.advancement_stats import apply_increases
                    dex_inc = min(4, max(0, 25 - unit.dexterity))
                    wis_inc = min(4, max(0, 25 - unit.wisdom))
                    incs = {k: v for k, v in (('dexterity', dex_inc), ('wisdom', wis_inc)) if v > 0}
                    if incs:
                        apply_increases(unit, incs, cap=25)
                    unit.feature_uses['body_and_mind_applied'] = 1
            if kit == 'druid':
                unit.feature_uses['nature_magician'] = 1
                _grant(unit, 'nature_magician')
            if kit == 'paladin' and unit.subclass == 'devotion':
                unit.feature_uses['holy_nimbus'] = 1
                _grant(unit, 'holy_nimbus')
                _grant(unit, 'end_holy_nimbus')
            if kit == 'rogue':
                unit.feature_uses['stroke_of_luck'] = 1
            if kit == 'bard':
                _grant(unit, 'power_word_heal')
                _grant(unit, 'power_word_kill')
            if kit == 'wizard':
                unit.feature_uses.setdefault('signature_spell_1', 1)
                unit.feature_uses.setdefault('signature_spell_2', 1)
        if next_level >= 2:
            if kit == "fighter":
                unit.feature_uses["action_surge"] = 2 if next_level >= 17 else 1
                # Fighter Features / Second Wind, SRD_CC_v5.2.pdf p47:
                # 2 (L1–3), 3 (L4–9), 4 (L10–20).
                if next_level >= 10:
                    unit.feature_uses['second_wind'] = 4
                elif next_level >= 4:
                    unit.feature_uses['second_wind'] = 3
                _grant(unit, "action_surge")
            if kit == "rogue":
                _grant(unit, "cunning_action")
            if kit == "cleric":
                unit.feature_uses["channel_divinity"] = 4 if next_level >= 18 else (3 if next_level >= 6 else 2)
            if kit == "sorcerer":
                unit.feature_uses["sorcery_points"] = next_level
            if kit == "druid":
                unit.feature_uses["wild_shape"] = 4 if next_level >= 17 else (3 if next_level >= 6 else 2)
            if kit == "paladin":
                unit.feature_uses["lay_on_hands"] = 5 * next_level
                unit.feature_uses["divine_smite_free"] = 1
                if not unit.fighting_style:
                    unit.fighting_style = "defense"
                    apply_fighting_style_bonuses(unit)
            if kit == "ranger":
                if not unit.fighting_style:
                    unit.fighting_style = "archery"
                    apply_fighting_style_bonuses(unit)
            for feat in CLASS_L2_FEATURES.get(kit, ()):
                _grant(unit, feat)
            if unit.spell_selection is None:
                for spell in CLASS_L2_SPELLS.get(kit, ()):
                    _grant(unit, spell)
    # Also backfill the sole SRD subclass when reviewing a legacy attained level.
    if kit == 'fighter' and unit.class_level >= 3 and not unit.subclass:
        unit.subclass = 'champion'
    from srd.spell_access import grant_selection
    from srd.feature_rules import sync_subclass_passives
    sync_subclass_passives(unit)
    # Character Advancement / Proficiency Bonus, rules/SRD_CC_v5.2.pdf p23.
    # Character projection builds the main weapon before leveling and offhand
    # afterward; existing arena offhand profiles need the same one-time delta.
    target_pb = proficiency_bonus_for_level(unit.class_level)
    delta = target_pb - unit.proficiency_bonus
    if delta:
        unit.proficiency_bonus = target_pb
        unit.attack_bonus += delta
        unit.melee_attack += delta
        if isinstance(unit.offhand_profile.get('attack_bonus'), int):
            unit.offhand_profile = {**unit.offhand_profile,
                                    'attack_bonus': unit.offhand_profile['attack_bonus'] + delta}
    from srd.c1_choices import sync
    sync(unit)
    from srd.c5_species import sync_species_traits
    from srd.c5_monk import apply_monk_martial_arts_to_unit
    from srd.c5_warlock import sync_warlock_traits
    sync_species_traits(unit)
    if kit == 'monk':
        apply_monk_martial_arts_to_unit(unit)
    if kit == 'warlock':
        sync_warlock_traits(unit)
    grant_selection(unit)
    return unit
